"""Standalone machine-dependent compatibility layer; upstream files remain untouched."""
from pathlib import Path
import asyncio,json
from aiohttp import web
from server import PromptServer
from .engine import Catalog,BUILD,MAIN_META,MAIN_ORDER,TOP_GROUPS,TOP_ORDER
ROOT=Path(__file__).parent
LOCAL=ROOT.parent/'ComfyUI-Danbooru-Anima-Prompt'
# 可选增强：仅当上游插件的关键文件确实存在时才合入，避免"目录在但缺文件"时报错
if not (LOCAL/'tags_enhanced.csv').is_file():LOCAL=None
CAT=Catalog(ROOT,LOCAL)
WEB_DIRECTORY='./web';NODE_CLASS_MAPPINGS={};NODE_DISPLAY_NAME_MAPPINGS={}
ROUTES=PromptServer.instance.routes

def options(data):
 o={'scope':data.get('scope','all'),'source':data.get('source','all'),'mode':data.get('mode','precision')}
 mains=data.get('mains') or data.get('main')
 if mains:
  o['mains']=mains if isinstance(mains,list) else [mains]
 return o
@ROUTES.get('/moss_vocab/status')
async def status(request):
 return web.json_response({'build':BUILD,**CAT.stats,'upstream_modified':False,'online_enabled':False,
  'mains':[{'id':k,'zh':TOP_GROUPS[k][0],'includes':TOP_GROUPS[k][1]} for k in TOP_ORDER],
  'note':'Optional categories with R18 badges inside them; unknown remains unclassified. Not a complete safety filter or full 335k taxonomy.'})
@ROUTES.post('/moss_vocab/search')
async def search(request):
 d=await request.json();r=await asyncio.to_thread(CAT.search,str(d.get('query',''))[:200],limit=d.get('limit',20),offset=d.get('offset',0),**options(d))
 # Always include success/tags for Anima compatibility.
 if isinstance(r,list):r={'success':True,'mode':'precision','tags':r,'version':CAT.version}
 return web.json_response(r)
@ROUTES.get('/moss_vocab/groups')
async def groups(request):return web.json_response(await asyncio.to_thread(CAT.groups_api,scope=request.query.get('scope','all'),source=request.query.get('source','all')))
@ROUTES.get('/moss_vocab/subgroups')
async def subgroups(request):return web.json_response(await asyncio.to_thread(CAT.subgroups_api,request.query.get('group_id',''),scope=request.query.get('scope','all'),source=request.query.get('source','all')))
@ROUTES.get('/moss_vocab/tags')
async def tags(request):
 d=request.query;r=await asyncio.to_thread(CAT.tags_api,d.get('subgroup_id',''),limit=int(d.get('limit',200)),offset=int(d.get('offset',0)),scope=d.get('scope','all'),source=d.get('source','all'));return web.json_response(r)
@ROUTES.get('/moss_vocab/random')
async def random_word(request):
 return web.json_response({'success':True,'tag':await asyncio.to_thread(CAT.random_api,scope=request.query.get('scope','all'),source=request.query.get('source','all'),main=request.query.get('main') or None)})
@ROUTES.post('/moss_vocab/clear_cache')
async def clear_cache(request):CAT.cache.clear();return web.json_response({'success':True,'version':CAT.version})
@ROUTES.get('/moss_vocab/colors')
async def colors(request):return web.json_response({})
print('[MOSS Anima vocabulary adapter]',BUILD,CAT.stats.get('unique_tags'),'tags; classified',CAT.stats.get('classified_tags'),'modes precision/category; original UI preserved')
