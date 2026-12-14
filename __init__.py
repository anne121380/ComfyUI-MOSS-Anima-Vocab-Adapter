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

def _bool(v,default=True):
 if isinstance(v,bool):return v
 if v is None:return default
 return str(v).strip().lower() not in ('0','false','no','off','')

def fmt_of(data):
 # 出口转换：库内下划线不动，只在 text 里换成空格；颜文字豁免；括号转义默认关。
 return {'underscore_to_space':_bool(data.get('underscore_to_space'),True),
         'escape_parentheses':_bool(data.get('escape_parentheses'),False)}

def options(data):
 # hide_nsfw 默认 True：黑名单语义，R18 词默认不出现在结果里（可显式关掉）。
 hn=_bool(data.get('hide_nsfw'),True)
 sc=data.get('scope','all')
 # scope=safe / pending 已废弃：旧客户端如果还发，折叠成黑名单模式，避免掉回 699 条白名单。
 if sc in ('safe','pending'):sc='all';hn=True
 o={'scope':sc,'source':data.get('source','all'),'mode':data.get('mode','precision'),'hide_nsfw':bool(hn),'fmt':fmt_of(data)}
 if data.get('subgroup'):o['subgroup']=str(data.get('subgroup'))[:80]
 mains=data.get('mains') or data.get('main')
 if mains:
  o['mains']=mains if isinstance(mains,list) else [mains]
 return o
@ROUTES.get('/moss_vocab/status')
async def status(request):
 return web.json_response({'build':BUILD,**CAT.stats,'upstream_modified':False,'online_enabled':False,
  'mains':[{'id':k,'zh':TOP_GROUPS[k][0],'includes':TOP_GROUPS[k][1]} for k in TOP_ORDER],
  'defaults':{'hide_nsfw':True,'underscore_to_space':True,'escape_parentheses':False,'min_post_count':500},
  'note':'分类浏览只覆盖通用词条：画家/作品/元信息与动漫角色仅可搜；R18 以黑名单徽标标注，默认隐藏，不代表完整安全库。'})
@ROUTES.post('/moss_vocab/search')
async def search(request):
 d=await request.json();r=await asyncio.to_thread(CAT.search,str(d.get('query',''))[:200],limit=d.get('limit',20),offset=d.get('offset',0),**options(d))
 # Always include success/tags for Anima compatibility.
 if isinstance(r,list):r={'success':True,'mode':'precision','tags':r,'version':CAT.version}
 return web.json_response(r)
@ROUTES.get('/moss_vocab/groups')
async def groups(request):return web.json_response(await asyncio.to_thread(CAT.groups_api,scope=request.query.get('scope','all'),source=request.query.get('source','all'),hide_nsfw=options(dict(request.query)).get('hide_nsfw',True)))
@ROUTES.get('/moss_vocab/subgroups')
async def subgroups(request):return web.json_response(await asyncio.to_thread(CAT.subgroups_api,request.query.get('group_id',''),scope=request.query.get('scope','all'),source=request.query.get('source','all'),hide_nsfw=options(dict(request.query)).get('hide_nsfw',True)))
@ROUTES.get('/moss_vocab/tags')
async def tags(request):
 d=request.query;o=options(dict(d));r=await asyncio.to_thread(CAT.tags_api,d.get('subgroup_id',''),limit=int(d.get('limit',200)),offset=int(d.get('offset',0)),scope=o['scope'],source=o['source'],hide_nsfw=o['hide_nsfw'],fmt=o['fmt']);return web.json_response(r)
@ROUTES.get('/moss_vocab/random')
async def random_word(request):
  o=options(dict(request.query));return web.json_response({'success':True,'tag':await asyncio.to_thread(CAT.random_api,scope=o['scope'],source=o['source'],main=request.query.get('main') or None,hide_nsfw=o['hide_nsfw'],fmt=o['fmt'])})
@ROUTES.post('/moss_vocab/clear_cache')
async def clear_cache(request):CAT.cache.clear();return web.json_response({'success':True,'version':CAT.version})
@ROUTES.get('/moss_vocab/colors')
async def colors(request):return web.json_response({})
print('[MOSS Anima vocabulary adapter]',BUILD,CAT.stats.get('unique_tags'),'tags; classified',CAT.stats.get('classified_tags'),'modes precision/category; original UI preserved')
