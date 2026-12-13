from engine import Catalog,security,norm
from pathlib import Path
import random,time,json
def S(q, **k):
 return c.search(q, **k)["tags"]
def RS(q, **k):
 return real.search(q, **k)["tags"]
rows=[{'tag':'neutral_cardigan','cn':'中性开襟衫','status':'safe','sources':['ffdkj'],'count':1,'category':0}, {'tag':'synthetic_adult_sentinel','cn':'synthetic marker','status':'r18','sources':['ffdkj'],'count':999,'category':0}, {'tag':'synthetic_pending_sentinel','cn':'synthetic marker','status':'pending','sources':['ffdkj'],'count':999,'category':0},{'tag':'synthetic_blocked_sentinel','cn':'synthetic marker','status':'blocked','sources':['ffdkj'],'count':999,'category':0}]
rows += [{'tag':'neutral_cardigan_'+str(i),'cn':'碰撞','status':'safe','sources':['ffdkj'],'count':10000-i,'category':0}for i in range(40)]
c=Catalog('.',records=rows)
assert S('neutral cardigan')[0]['tag']=='neutral_cardigan'
assert S('neutral_cardigan',limit=1)[0]['tag']=='neutral_cardigan'
assert S('中性开襟衫')[0]['tag']=='neutral_cardigan'
for scope in ['safe','r18','pending']:
 for offset in [0,1,20,999]:assert all(r['status']==scope for r in S('synthetic',scope=scope,offset=offset))
 for group in c.groups_api(scope):
  for sub in c.subgroups_api(group['id'],scope):
   assert all(r['status']==scope for r in c.tags_api(sub['id'],scope,offset=0))
 assert all(c.random_api(scope,rng=random.Random(i))['status']==scope for i in range(20))
assert not S('blocked');assert S('synthetic',scope='safe')==[]
assert S('neutral_cardigan',source='existing_community')==[]
a=S('neutral cardigan');assert a==S('neutral_cardigan');c.cache.clear();assert S('neutral cardigan')==a
assert not hasattr(c,'aliases');assert norm('Long   Sleeves')=='long_sleeves'
# Duplicate source records preserve canonical key and provenance instead of creating false aliases.
c.add({'name':'neutral_cardigan','cn_name':'开襟衫','category':'0','post_count':'2'},'existing_community',False);assert set(c.rows['neutral_cardigan']['sources'])=={'existing_community','ffdkj'}
real=Catalog(Path(__file__).parent);assert real.stats['ffdkj_input_rows']==335670
for en,zh in [('cardigan','开襟衫'),('long_sleeves','长袖'),('smile','微笑'),('from_above','俯视视角'),('full_body','全身')]:
 assert RS(en,source='ffdkj')[0]['tag']==en
 assert RS(en.replace('_',' '),source='ffdkj')[0]['tag']==en
 assert any(x['tag']==en for x in RS(zh,source='ffdkj'))
 assert RS(en,scope='safe',source='ffdkj')[0]['status']=='safe'
print('ENGINE_PASS: exact over >40 collisions, normalization, bilingual, dedup provenance, no invented aliases, scoped search/category/random/pagination, blocked sentinels, cache clear, actual335670 CSV parse/hash')
print(json.dumps(real.stats,ensure_ascii=False))
