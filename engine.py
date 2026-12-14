"""Machine-local vocabulary adapter. Upstream Anima source/DB untouched."""
import csv,json,io,re,hashlib,collections,random
from pathlib import Path
BUILD='t171-20261214a'
# 对外口径：安全策略是「黑名单式」——只给命中敏感词法的词打 🈲，其余不挂徽标。
# 旧版给 33 万条全挂「待分类」，界面上看起来像词库没做完，已废弃。
BADGE={'safe':'','r18':'R18（18🈲）','pending':'','blocked':'不提供'}
NEUTRAL='''cardigan long_sleeves short_sleeves smile closed_mouth open_mouth full_body upper_body lower_body portrait close-up cowboy_shot from_above from_below from_side profile front_view back_view looking_at_viewer looking_away looking_back looking_up looking_down standing sitting walking running jumping waving pointing reading writing drawing cooking eating drinking sleeping holding_book book chair table desk window door hallway classroom library garden park street city forest mountain beach sky cloud tree flower grass sunlight daylight sunset sunrise night rain snow blue_sky cloudy_sky indoors outdoors room bedroom living_room kitchen school building bridge river lake ocean water landscape scenery background simple_background white_background black_background gradient_background blurry_background depth_of_field bokeh perspective vanishing_point light_rays backlighting rim_lighting soft_lighting shadow reflection monochrome greyscale lineart sketch comic manga speech_bubble text english_text chinese_text clothes clothing outfit shirt blouse cardigan sweater jacket coat dress skirt pants trousers shorts jeans suit uniform school_uniform long_skirt pleated_skirt knee-length_skirt boots shoes sneakers loafers sandals socks hat cap beret scarf gloves necktie ribbon bow hair_bow hair_ribbon belt bag handbag backpack umbrella glasses earrings necklace bracelet watch holding holding_hands hands_together hand_on_hip crossed_arms arms_up arms_behind_back outstretched_arms bent_over leaning kneeling crouching sitting_on_chair sitting_on_bench crossed_legs legs_together feet bare_hands hand fingers wrist elbow shoulder knee ankle hair long_hair short_hair medium_hair straight_hair wavy_hair curly_hair braid single_braid twin_braids ponytail high_ponytail low_ponytail twintails bangs blunt_bangs sidelocks hair_over_one_eye parted_bangs ahoge eyes blue_eyes green_eyes brown_eyes grey_eyes purple_eyes red_eyes orange_eyes black_eyes yellow_eyes heterochromia closed_eyes wink happy sad crying tears laughing grin surprised confused embarrassed angry serious expressionless pensive nervous worried excited peaceful gentle_smile blush head_tilt tilted_head furrowed_brow raised_eyebrows sweatdrop wind floating falling reaching reaching_out turning turning_head facing_viewer facing_away facing_another two_shot wide_shot dutch_angle high_angle low_angle eye-level_shot overhead_view three-quarter_view feet_out_of_frame cropped multiple_views four-panel_comic 4koma panel_border white_border black_border gutters checkered striped plaid floral_print polka_dot solid_color button buttons collar shirt_collar sailor_collar turtleneck hood zipper pocket pockets cuffs rolled_up_sleeves sleeves_rolled_up open_jacket open_cardigan winter_clothes summer_clothes autumn_clothes spring_clothes casual formal sportswear raincoat trench_coat overcoat duffel_coat blazer vest waistcoat pullover knitwear cable_knit loose_clothes oversized_clothes layered_clothes sitting_on_ground sitting_on_floor walking_towards_viewer walking_away carrying shopping_bag paper_bag coffee_cup teacup mug plate bowl chopsticks fork spoon food bread cake fruit apple orange banana strawberry dog cat bird butterfly fish animal potted_plant bookshelf stairs staircase fence railing pavement road crosswalk train bus bicycle car bench sofa cushion curtain carpet rug wooden_floor tiles brick_wall stone_wall wallpaper ceiling ceiling_light lamp chandelier mirror picture_frame clock calendar notebook pencil pen paintbrush easel camera microphone headphones piano guitar violin staff treble_clef music_note musical_note sparkle star moon sun planet rainbow heart circle square triangle rectangle abstract geometric pattern texture watercolor oil_painting colored_pencil ink brush_strokes screentone hatching crosshatching linework clean_lines detailed_background flat_color cel_shading soft_shading hard_shadow limited_palette warm_colors cool_colors pastel_colors muted_colors vibrant_colors high_contrast low_contrast symmetrical asymmetrical centered_composition rule_of_thirds negative_space dynamic_pose action_pose still_life landscape_orientation portrait_orientation panoramic wide_angle fisheye telephoto lens_flare sunlight_through_trees dappled_sunlight morning afternoon evening dawn dusk summer autumn winter spring fog mist snowflakes falling_leaves cherry_blossoms petals fireflies street_lamp traffic_light signboard shop cafe restaurant bookstore school_hallway classroom_desk school_chair wooden_chair wooden_table open_book closed_book turning_page reading_book holding_cup holding_umbrella holding_bag standing_beside_chair sitting_at_table sitting_at_desk'''.split()
SAFE=set(NEUTRAL)
SAFE.update(['hoodie', 'parka', 'anorak', 'windbreaker', 'peacoat', 'fur_coat', 'labcoat', 'kimono', 'yukata', 'hanbok', 'cheongsam', 'qipao', 'apron', 'overalls', 'jumpsuit', 'romper', 'bodysuit', 'turtleneck_sweater', 'polo_shirt', 'tank_top', 'tube_top', 'crop_top', 'buttoned_shirt', 'dress_shirt', 'evening_gown', 'sundress', 'miniskirt', 'pencil_skirt', 'culottes', 'cargo_pants', 'chinos', 'leggings', 'pantyhose', 'thighhighs', 'kneehighs', 'mary_janes', 'high_heels', 'sandals_slippers', 'slippers', 'flip_flops', 'loafers', 'oxfords', 'sneakers_running', 'belt_buckle', 'suspenders', 'necktie_loose', 'bowtie', 'cravat', 'choker', 'brooch', 'cufflinks', 'wristwatch', 'pocket_watch', 'sitting_down', 'standing_on_one_leg', 'walking_on_street', 'running_forward', 'jumping_up', 'kneeling_down', 'crouching_down', 'lying_on_back', 'lying_on_side', 'leaning_forward', 'leaning_back', 'stretching_arms', 'hugging', 'holding_hands_with_another', 'waving_hand', 'pointing_finger', 'reading_book', 'writing_notes', 'cooking_food', 'eating_food', 'drinking_tea', 'sleeping_peacefully', 'talking', 'laughing_out_loud', 'crying_with_tears', 'closed_mouth_smile', 'open_mouth_smile', 'shy_smile', 'nervous_smile', 'sad_smile', 'tearful_eyes', 'angry_eyes', 'determined_eyes', 'surprised_eyes', 'sleepy_eyes', 'half-closed_eyes', 'sparkling_eyes', 'cafe_interior', 'restaurant_interior', 'bookstore_interior', 'library_interior', 'museum_interior', 'train_station', 'bus_stop', 'city_street', 'residential_street', 'alley', 'park_bench', 'flower_field', 'sunflower_field', 'cherry_blossom_tree', 'bamboo_forest', 'lakeside', 'seaside_cliff', 'harbor', 'bridge_over_river', 'mountain_path', 'snowy_mountain', 'desert_dunes', 'rainy_street', 'snowy_street', 'night_street', 'neon_lights', 'streetlamp', 'moonlight', 'starry_sky', 'cloudy_day', 'sunny_day', 'hoodie_up', 'hoodie_down', 'open_coat', 'closed_coat', 'rolled_sleeves', 'unbuttoned_shirt', 'tucked_in', 'shirt_tucked_out'])
for color in 'white black blue red green yellow purple orange pink brown grey gray beige navy'.split():
 for noun in 'hoodie parka coat sweater dress skirt pants jeans jacket blouse shirt boots shoes socks gloves scarf hat'.split(): SAFE.add(color+'_'+noun)
for color in 'white black blue red green yellow purple orange pink brown grey gray beige navy aqua cyan magenta silver gold blonde'.split():
 for noun in 'shirt blouse cardigan sweater jacket coat dress skirt pants trousers shorts jeans suit scarf hat cap ribbon bow bag shoes boots socks gloves'.split():SAFE.add(color+'_'+noun)
SAFE.update(c+'_hair' for c in 'black white brown blonde blue red green pink purple orange silver grey gray multicolored'.split())
ADULT=re.compile(r'(^|_)(nsfw|nude|naked|sex|sexual|porn|hentai|fetish|bondage|bdsm|penetration|masturbation|orgasm|cum|semen|genitals|nipples?)(_|$)',re.I)
YOUTH=re.compile(r'(^|_)(child|children|underage|minor|loli|shota|toddler|infant)(_|$)',re.I)
# 元信息类名字：社区 CSV 里 category 常为 0，不能只靠分类号，靠名字再兜一层。
# highres / absurdres 不在此列——它们是「起手式」里的有效词，不能误杀。
NONBROWSE_NAME=re.compile(r'(^|_)(artist_name|copyright_name|character_name|signature|watermark|username|twitter_username|pixiv_username|web_address|paid_reward|md5_mismatch|tagme|dated|commentary|scanned|translation_request|translated|untranslatable_commentary|commission|artist_request|character_request|virtual_youtuber|ugoira|bad_id|bad_pixiv_id|bad_source|bad_twitter_id|bad_link|mosaic_censoring|bar_censor|cosplay|reference_sheet)(_|$)',re.I)

# 起手式：高频骨架词，独立一级分类，排在「全部」之后。
# 允许收录库里没有的 SD 风格常用词（masterpiece 等），缺失时合成一条虚拟词条。
STARTER_ORDER=['count','quality','framing','camera']
STARTER_META={
 'count':{'zh':'人数与主体','tags':'''1girl 1boy 1other 2girls 2boys 2others 3girls 3boys 3+girls 4girls 4boys 4+girls 5girls 5+girls 6+girls 6+boys multiple_girls multiple_boys multiple_others solo solo_focus solo_girl duo trio quartet group crowd ensemble couple male_female female_only male_only multiple_views character_focus group_of_people classmate_focus family friends'''.split()},
 'quality':{'zh':'画质与美学','tags':'''masterpiece best_quality very_aesthetic newest amazing_quality absurdres highres detailed ultra_detailed extremely_detailed highly_detailed high_quality high_resolution very_high_resolution intricate_details sharp_focus beautiful gorgeous stunning 8k 4k 2k official_art illustration cell_shading flat_color monochrome greyscale watercolor oil_painting pixel_art 3d realistic photorealistic anime_style semi-realistic aesthetic vibrant_colors pastel_colors muted_colors high_contrast cinematic_lighting dramatic_lighting soft_lighting award_winning trending_on_artstation trending_on_pixiv'''.split()},
 'framing':{'zh':'景别与构图','tags':'''close-up extreme_close-up portrait upper_body upper_body_only bust_shot cowboy_shot half_body medium_shot knee_up thigh_up waist_up full_body wide_shot very_wide_shot extreme_wide_shot lower_body head_out_of_frame feet_out_of_frame hands_out_of_frame full_page panel_border split_screen multiple_panels comic 4koma letterboxed border perspective vanishing_point foreshortening rule_of_thirds symmetry centered cropped out_of_frame scenery_focus background_focus foreground_focus'''.split()},
 'camera':{'zh':'相机与身位','tags':'''from_above from_below from_side from_behind from_outside straight-on pov point_of_view facing_viewer facing_away facing_another looking_at_viewer looking_at_another looking_back looking_to_the_side looking_away looking_up looking_down looking_forward three-quarter_view profile back_view side_view front_view eye_contact no_eye_contact wide_angle fisheye aerial_view overhead_view high_angle low_angle eye_level over_shoulder rotated upside-down selfie'''.split()},
}


# 人物分类的核心词：身份/职业、种族、体型。
# 词法启发式会把 maid 当服装、knight 里的 "night" 当场景，所以这张表优先于启发式。
# 人工词表：身份/职业、物种（种族）、整体身形（体型）。
# 边界：局部器官特征（耳朵/尾巴/翅膀/角）留在「外貌」，不在这里。
IDENTITY_LIST={
 '身份/职业':"""maid nurse nun soldier teacher idol waitress chef doctor police officer detective
secretary office_lady miko witch wizard knight samurai ninja pirate monk priest priestess
emperor empress princess prince student classmates""".split(),
 # 只收词库里真实存在的词（不再造词凑数）；doll 是道具词，已移出。
 '种族':"""cat_girl fox_girl wolf_girl dog_girl horse_girl cow_girl sheep_girl deer_girl mouse_girl
tiger_girl lion_girl bear_girl panda_girl raccoon_girl squirrel_girl hamster_girl goat_girl pig_girl
snake_girl shark_girl whale_girl jellyfish_girl crab_girl bee_girl moth_girl butterfly_girl spider_girl
scorpion_girl frog_girl turtle_girl penguin_girl owl_girl crow_girl swan_girl phoenix_girl unicorn_girl
dragon_girl demon_girl monster_girl monster_boy slime_girl ghost_girl bird_girl plant_girl
rabbit_girl rabbit_boy
elf dark_elf high_elf dwarf orc goblin ogre giantess giant fairy angel fallen_angel seraph demon
vampire werewolf mermaid merman centaur harpy lamia arachne minotaur satyr dryad nymph valkyrie
kitsune nekomata tengu kappa oni tanuki bakeneko yuki_onna jiangshi ghost zombie skeleton mummy lich
ghoul golem dragon furry chimera spirit
robot android cyborg mecha mecha_musume alien living_doll puppet marionette""".split(),
 '体型':"""chibi muscular muscular_female muscular_male abs toned curvy wide_hips thick_thighs
long_legs narrow_waist broad_shoulders height_difference size_difference mature_female mature_male old
petite plump fat skinny tall_female tall_male short_male thick_arms muscular_arms long_torso
slender slim chubby athletic voluptuous hourglass_figure""".split(),
}
IDENTITY={}
for _sub,_tags in IDENTITY_LIST.items():
 for _t in _tags:
  IDENTITY.setdefault(re.sub(r'[\s_]+','_',_t.strip().lower()),_sub)

# 颜文字：符号特征 + 常见清单，命中即归到「表情 / 颜文字」，输出时豁免下划线转换。
KAOMOJI_LIST=set('''^_^ >_< o_o O_O ;_; @_@ x_x X_X =_= -_- ^o^ ^w^ u_u *_* >_o o3o uwu owo orz -w- >.< ;w; :d :D :p :P :o :O :3 :| :/ :\\ :q :Q :T :t :< :> =w= xd XD'''.split())
KAOMOJI_RE=re.compile(r'^[\^\>\<;:@=xXoO0_\-\|/\\(\)\[\]\.\?]{2,}$')

# 分类浏览默认门槛：过滤极低频废词与超长组合词（搜索不受影响）。
MIN_BROWSE_COUNT=500
MAX_TAG_LEN=64

# 道具/玩偶类：doll 在 Danbooru 里多数指「抱着的玩偶」，不是种族，归到物件。
OBJECTS={'doll':'手持物','stuffed_toy':'手持物','plushie':'手持物','pillow':'手持物'}

# 个别词的语义纠正（上游把 body_horror / string_of_fate 塞进了 handwear 类）。
MANUAL_OVERRIDE={
 'body_horror':('style','画风'),
 'string_of_fate':('accessories','手持物'),
}
# 子分组合并：上游 taxonomy 把不少词塞进 1~11 条的空壳子分组（手套里甚至混进了
# body_horror、string_of_fate 这类完全无关的词），这里把空壳并进语义最近的兄弟组。
SUB_MERGE={
 ('hair','发质相关'):'发型发色',('hair','发型'):'发型发色',
 ('clothing','手套'):'服装点缀',
 ('expression','词汇表情启发'):'表情',
 ('camera','词汇构图启发'):'构图',
 ('scene','背景'):'场景',
 ('light','光线'):'氛围天气',
 ('style','图案'):'画风',('style','美学风格'):'画风',
}

# User-facing 12 semantic mains. R18 is NOT a semantic partition.
MAIN_ORDER=['starter','people','appearance','hair','clothing','accessories','action','expression','camera','scene','light','style']
MAIN_META={
 'starter':{'zh':'起手式','en':['starter','skeleton','boilerplate'],'cn':['起手式','骨架词','常用词','起手']},
 'people':{'zh':'人物/角色','en':['people','character','characters'],'cn':['人物','角色','角色名']},
 'appearance':{'zh':'外貌/身体','en':['appearance','body','eyes'],'cn':['外貌','身体','眼睛','体型']},
 'hair':{'zh':'发型/发色','en':['hair'],'cn':['头发','发型','发色']},
 'clothing':{'zh':'服装','en':['clothing','clothes','outfit','attire','dress','shirt','pants'],'cn':['服装','衣服','服饰','外套']},
 'accessories':{'zh':'配饰/物件','en':['accessories','objects','props','equipment','weapon'],'cn':['配饰','物件','道具','武器','饰品']},
 'action':{'zh':'动作/姿势','en':['action','pose','poses','gesture','posture'],'cn':['动作','姿势','姿态','手势']},
 'expression':{'zh':'表情/情绪','en':['expression','emotion','face'],'cn':['表情','情绪','神情']},
 'gaze':{'zh':'视线/朝向','en':['gaze','looking','orientation'],'cn':['视线','朝向','看向']},
 'camera':{'zh':'镜头/构图','en':['camera','composition','angle','shot'],'cn':['镜头','构图','视角','景别']},
 'scene':{'zh':'场景/背景','en':['scene','background','scenery','setting','location'],'cn':['场景','背景','地点','环境']},
 'light':{'zh':'光线/天气/氛围','en':['light','lighting','weather','atmosphere'],'cn':['光线','天气','氛围','光影']},
 'style':{'zh':'画风/技法','en':['style','artstyle','technique','medium'],'cn':['画风','技法','风格','画法']},
}
# Mexes slot -> (main, sub). Only approved mappings applied to existing local tags.
SLOT_MAP={
 'other:character':('people','角色'),'appearance:demographics':('people','身份/职业'),
 'appearance:anatomy':('appearance','身体'),'appearance:eyes':('appearance','眼睛'),
 'appearance:hair':('hair','发型发色'),
 'clothing:outfit':('clothing','整套/连衣裙'),'clothing:top':('clothing','上衣'),'clothing:bottom':('clothing','下装'),
 'clothing:underwear':('clothing','内衣类'),'clothing:headwear':('clothing','头饰帽类'),'clothing:eyewear':('clothing','眼镜'),
 'clothing:legwear':('clothing','袜类'),'clothing:footwear':('clothing','鞋靴'),'clothing:accents':('clothing','服装点缀'),
 'equipment:weapon':('accessories','武器'),'equipment:handheld':('accessories','手持物'),
 'pose:posture':('action','姿势'),'pose:gesture':('action','手势'),'pose:kinetic':('action','动态'),
 'pose:combat':('action','战斗动作'),'pose:interaction':('action','互动'),
 'pose:expression':('expression','表情'),'pose:physiological':('expression','生理反应'),
 'pose:camera':('camera','镜头'),
 'scenery:setting':('scene','场景'),'scenery:props':('scene','场景道具'),'scenery:atmosphere':('light','氛围天气'),
 'other:style':('style','画风'),'other:layout':('camera','版式'),
 'creature:animal':('accessories','动物'),
}
# Local Anima tag_groups.json fallback when Mexes has no approved slot.
ANIMA_GROUP_MAP={
 'hair':('hair','发质相关'),'hair_color':('hair','发色'),'hair_styles':('hair','发型'),
 'eyes_tags':('appearance','眼睛'),'body_parts':('appearance','身体'),'skin_color':('appearance','肤色'),
 'attire':('clothing','服装组'),'legwear':('clothing','袜类'),'handwear':('clothing','手套'),'headwear':('clothing','头饰帽类'),
 'accessories':('accessories','配饰'),'posture':('action','姿势'),'gestures':('action','手势'),
 'face_tags':('expression','表情'),'backgrounds':('scene','背景'),'image_composition':('camera','构图'),
 'focus_tags':('camera','焦点'),'lighting':('light','光线'),'colors':('style','色彩主题'),
 'patterns':('style','图案'),'visual_aesthetic':('style','美学风格'),
}
# User-facing 7 top categories and the semantic mains they include.
TOP_GROUPS={
  'starter':('起手式',['starter']),
  'people':('人物',['people']),
 'clothing':('服装',['clothing','accessories']),
 'style':('画风',['style','camera']),
 'scene':('背景',['scene','light']),
 'action':('动作',['action']),
 'expression':('表情',['expression']),
 'appearance':('外貌',['appearance','hair']),
}
TOP_ORDER=['starter','people','clothing','style','scene','action','expression','appearance']

GAZE_TAGS=set('looking_at_viewer looking_away looking_back looking_up looking_down looking_to_the_side looking_at_another facing_viewer facing_away facing_another eye_contact'.split())

def norm(s):return re.sub(r'[\s_]+','_',str(s).strip().lower())
def decode(raw):
 for enc in ['utf-8-sig','gb18030']:
  try:return raw.decode(enc),enc
  except UnicodeError:pass
 raise ValueError('Unsupported CSV encoding')
US_RE=re.compile(r'(?<=[A-Za-z0-9])_(?=[A-Za-z0-9])')

def format_tag_text(tag,kaomoji=False,underscore_to_space=True,escape_parentheses=False):
 """出口转换：库内下划线不变，只在输出 text 时替换；颜文字豁免；括号转义可选。"""
 out=tag
 if underscore_to_space and not kaomoji:
  out=US_RE.sub(' ',out)
 if escape_parentheses and ('(' in out or ')' in out):
  out=out.replace('(','\\(').replace(')','\\)')
 return out

def is_kaomoji(name):
 """颜文字判定：常见清单 + 纯符号形状。"""
 return name in KAOMOJI_LIST or bool(KAOMOJI_RE.match(name))


def security(name,flags):
 if YOUTH.search(name) and ADULT.search(name):return 'blocked','restricted combination'
 if flags or ADULT.search(name):return 'r18','source nsfw=1 or explicit lexical marker (not exhaustive)'
 if name in SAFE:return 'safe','reviewed neutral vocabulary allowlist'
 return 'pending','unreviewed; general category / nsfw=0 is not safety proof'

class Catalog:
 def __init__(self,root,local_root=None,records=None):
  self.root=Path(root);self.rows={};self.cache=collections.OrderedDict();self.stats={};self.anima_groups={};self.mexes={};self.version=BUILD;self.min_count=MIN_BROWSE_COUNT
  self.alias_index={};self.main_index=collections.defaultdict(list);self.sub_index=collections.defaultdict(list)
  if records is not None:
   for x in records:self.rows[x['tag']]=dict(x)
  else:
   if not (self.root/'data/ffdkj_v2026-11-01.csv').is_file():
    raise RuntimeError('缺少词库文件 data/ffdkj_v2026-11-01.csv。请到本插件的 Release 页面下载 vocab_data.zip 并解压到插件根目录后重启 ComfyUI。')
   manifest=json.loads((self.root/'data/snapshot.json').read_text(encoding='utf8'));raw=(self.root/'data/ffdkj_v2026-11-01.csv').read_bytes();assert hashlib.sha256(raw).hexdigest()==manifest['sha256'],'Snapshot hash mismatch'
   text,enc=decode(raw);reader=csv.DictReader(io.StringIO(text),quotechar="'");bad=0;total=0
   for r in reader:
    total+=1
    if None in r or set(r)!=set(['name','category','cn_name','post_count']):bad+=1;continue
    self.add(r,'ffdkj',False)
   assert not bad,('Invalid CSV records',bad)
   self.version+=':'+manifest['sha256'][:16];self.stats['ffdkj_input_rows']=total
   local_csv=Path(local_root)/'tags_enhanced.csv' if local_root else None
   if local_csv is not None and local_csv.is_file():
    try:
     p=Path(local_root);raw=local_csv.read_bytes();text,enc=decode(raw);nsfw=collections.Counter();total=0
     for r in csv.DictReader(io.StringIO(text)):
      total+=1;flag=r.get('nsfw','').strip()=='1';nsfw[r.get('nsfw','')]+=1;self.add(r,'existing_community',flag)
     self.stats['existing_input_rows']=total;self.stats['existing_nsfw_flags']=dict(nsfw)
     self.version+=':'+hashlib.sha256(raw).hexdigest()[:12]
     try:
      g=json.loads((p/'py/tag_groups.json').read_text(encoding='utf8'))
      for group,tags in g.get('group_to_tags',{}).items():
       for name in tags:
        if name=='tag_groups':continue
        self.anima_groups.setdefault(norm(name),[]).append(group)
     except (OSError,ValueError):pass
    except (OSError,ValueError):pass
   self._load_mexes()
  # 起手式用词表（去重，先出现的子分组优先）
  starter_of={}
  for sub in STARTER_ORDER:
   for t in STARTER_META[sub]['tags']:
    starter_of.setdefault(norm(t),sub)
  # 库里没有的起手式词（masterpiece / 1girl 等）补一条虚拟词条，保证能检索和插词
  for t,sub in starter_of.items():
   if t not in self.rows:
    self.rows[t]={'tag':t,'cn':'','category':0,'count':0,'sources':['starter'],
                  'status':'safe','basis':'curated starter vocabulary'}
  # 人工身份/种族/体型词表里，库里没有的也补一条（bunny_girl / slender 这类常用词），
  # 否则分组永远补不满。合成词 count=0，靠 is_curated 绕过热度门槛。
  for t,sub in IDENTITY.items():
   if t not in self.rows:
    self.rows[t]={'tag':t,'cn':'','category':0,'count':0,'sources':['curated_identity'],
                  'status':'safe','basis':'curated identity vocabulary'}
  self.names=sorted(self.rows)
  for name,r in self.rows.items():
   r.setdefault('status','pending');r.setdefault('basis','unreviewed');r.setdefault('sources',['fixture']);r.setdefault('count',0);r.setdefault('cn','');r.setdefault('category',0)
   # 画家(1)/作品(3)/元信息(5) 只做「可搜」不做「可浏览」：不进分类树、不计入待映射统计。
   # 社区 CSV 的 category 多为 0，所以名字兜底再判一次元信息。
   r['browse']=r['category'] not in (1,3,5) and not NONBROWSE_NAME.search(name)
   main,sub,prov=self.classify(name,r)
   if name in starter_of:
    # 起手式优先：1girl 这类从「人物」里拎出来，highres 这类元信息词也在这里保留。
    main,sub,prov='starter',starter_of[name],'curated starter vocabulary'
    r['browse']=True;r['is_starter']=True;r['status']='safe';r['basis']='curated starter vocabulary'
   elif is_kaomoji(name):
    main,sub,prov='expression','颜文字','kaomoji symbol pattern'
    r['browse']=True;r['is_kaomoji']=True
   elif name in OBJECTS:
    main,sub,prov='accessories',OBJECTS[name],'curated object vocabulary'
    r['browse']=True
   elif name in IDENTITY:
    main,sub,prov='people',IDENTITY[name],'curated identity vocabulary'
    r['is_curated']=True;r['browse']=True
    # 人工词表里的中性描述词（muscular / curvy / mature_female / elf …）常被上游打上
    # nsfw=1，导致默认被黑名单隐藏。这里只对明确不带成人词法的词放行。
    if not ADULT.search(name) and not YOUTH.search(name):
     r['status']='safe';r['basis']='curated identity vocabulary'
   elif r['category']==4:
    # 10.4 万动漫角色：语义仍属 people，但默认不进分类浏览，只保留搜索。
    r['browse']=False;r['browse_reason']='character'
   _ov=MANUAL_OVERRIDE.get(name)
   if _ov:main,sub=_ov
   _m=SUB_MERGE.get((main,sub))
   if _m:sub=_m
   r['main']=main;r['sub']=sub;r['taxonomy_basis']=prov
   r['_terms']=tuple(norm(x)for x in re.split('[,，;；]',r['cn'])if x.strip())
   # Keep legacy group field for old drawer compatibility, but never make R18 a semantic group.
   r['group']=main if main!='unclassified' else 'unclassified'
   if main!='unclassified':
    self.main_index[main].append(r);self.sub_index[(main,sub)].append(r)
  for lst in list(self.main_index.values())+list(self.sub_index.values()):
   lst.sort(key=lambda r:(-r['count'],r['tag']))
   browsable=[r for r in self.rows.values() if r['browse']]
   chars=sum(1 for r in self.rows.values() if r.get('browse_reason')=='character')
   bn=len(browsable);meta_nb=len(self.rows)-bn-chars
   classified=sum(1 for r in browsable if r['main']!='unclassified');unmapped=bn-classified
   # 分类树里实际会显示的（过了热度门槛和长度门槛）——这才是用户看到的「可浏览」。
   visible=[r for r in browsable if r['main']!='unclassified' and self.browse_ok(r)]
   visible_unmapped=[r for r in browsable if r['main']=='unclassified' and self.browse_ok(r)]
   flagged=sum(1 for r in self.rows.values() if r['status'] in ('r18','blocked'))
   def _pct(a,b):return round(100.0*a/b,1) if b else 0.0
   total=len(self.rows)
   # 三层口径：全库 / 可浏览通用词 / 过门槛后实际展示。分母不同，不要混着报。
   coverage={'full':{'total':total,'classified':classified,'classified_pct':_pct(classified,total),
                      'character':chars,'character_pct':_pct(chars,total),
                      'nonbrowse':meta_nb,'nonbrowse_pct':_pct(meta_nb,total),
                      'unmapped':unmapped,'unmapped_pct':_pct(unmapped,total)},
             'browsable':{'total':bn,'classified':classified,'classified_pct':_pct(classified,bn),
                          'unmapped':unmapped,'unmapped_pct':_pct(unmapped,bn)},
             'visible':{'total':len(visible)+len(visible_unmapped),'classified':len(visible),
                        'classified_pct':_pct(len(visible),len(visible)+len(visible_unmapped)),
                        'unmapped':len(visible_unmapped),
                        'unmapped_pct':_pct(len(visible_unmapped),len(visible)+len(visible_unmapped)),
                        'min_post_count':MIN_BROWSE_COUNT}}
   self.stats.update(unique_tags=len(self.rows),status_counts=dict(collections.Counter(r['status']for r in self.rows.values())),
     semantic_counts=dict(collections.Counter(r['main']for r in browsable)),
     source_counts={src:sum(src in r['sources']for r in self.rows.values())for src in ['ffdkj','existing_community']},
     browsable_tags=bn,nonbrowse_tags=meta_nb,character_tags=chars,
     starter_tags=sum(1 for r in self.rows.values() if r.get('is_starter')),
     kaomoji_tags=sum(1 for r in self.rows.values() if r.get('is_kaomoji')),
     classified_tags=classified,unclassified_tags=unmapped,
     coverage=coverage,
     safety={'policy':'blacklist','flagged':flagged,'unreviewed':len(self.rows)-flagged,
             'note':'R18 徽标由词法与来源标记判定，未命中不代表人工审核为安全'},
     mexes_approved_slots=len(self.mexes),aliases_verified=0,version=self.version,scope_default='all',
     private_reference_imported=False,modes=['precision','category'],r18_partition='badge_only')
 def _load_mexes(self):
  path=self.root/'data/mexes_tags.csv'
  if not path.exists():self.stats['mexes_loaded']=False;return
  man=json.loads((self.root/'data/mexes_manifest.json').read_text(encoding='utf8'))
  raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==man['sha256'],'Mexes taxonomy hash mismatch'
  for r in csv.DictReader(io.StringIO(raw.decode('utf-8'))):
   if r.get('status')!='approved':continue
   slot=r.get('slot')or''
   if slot not in SLOT_MAP:continue
   tag=norm(r['tag']);self.mexes[tag]=slot
   for a in (r.get('aliases') or '').split(','):
    a=norm(a)
    if a:self.mexes.setdefault(a,slot)
  self.stats['mexes_loaded']=True;self.stats['mexes_license']=man.get('license');self.version+=':mexes'+man['sha256'][:12]
 def add(self,r,src,flag):
  name=norm(r.get('name',''))
  if not name:return
  status,basis=security(name,flag)
  try:count=max(0,int(r.get('post_count')or 0));cat=int(r.get('category')or 0)
  except (TypeError,ValueError):count=0;cat=0
  if name in self.rows:
   old=self.rows[name];old['sources']=sorted(set(old['sources']+[src]));old['count']=max(old['count'],count)
   if status in ['r18','blocked'] and old['status']!='blocked':old['status']=status;old['basis']=basis
   if not old['cn']:old['cn']=r.get('cn_name','')
   return
  self.rows[name]={'tag':name,'cn':r.get('cn_name','')or'','category':cat,'count':count,'sources':[src],'status':status,'basis':basis}
 def classify(self,name,r):
  # Danbooru type first for people/characters only when no better clothing/action mapping.
  if name in GAZE_TAGS:return 'gaze','视线','curated gaze list'
  slot=self.mexes.get(name)
  if slot and slot in SLOT_MAP:
   main,sub=SLOT_MAP[slot]
   if slot=='pose:camera' and name in GAZE_TAGS:return 'gaze','视线','mexes pose:camera + gaze list'
   return main,sub,'mexes approved '+slot
  # Anima local groups as secondary provenance, only for tags that exist in current catalog.
  for g in self.anima_groups.get(name,[]):
   if g in ANIMA_GROUP_MAP:main,sub=ANIMA_GROUP_MAP[g];return main,sub,'anima tag_groups.json:'+g
  cat=r.get('category',0)
  if cat==4:return 'people','角色','danbooru character type'
  if cat in [1,3,5]:return 'unclassified',{1:'artist',3:'copyright',5:'meta'}[cat],'danbooru non-general type left unclassified for browse'
  # Lexical public heuristics for general tags (cat 0) + SAFE allowlist expansions.
  # Provenance: local curated stems / public Danbooru-style names already in ffdkj/community — not private 1498 corpus.
  cloth_keys=('shirt','blouse','coat','cardigan','dress','skirt','pants','trousers','sleeves','sweater','jacket','clothes','suit','boots','shoes','socks','hat','scarf','gloves','hoodie','parka','kimono','yukata','apron','overalls','jumpsuit','turtleneck','polo','tank_top','leggings','pantyhose','thighhighs','necktie','bowtie','choker','vest','waistcoat','raincoat','trench','overcoat','blazer','pullover','knitwear','robe','cloak','cape','uniform','serafuku','sailor')
  action_keys=('standing','sitting','walking','running','jumping','waving','pointing','reading','writing','drawing','cooking','eating','drinking','sleeping','holding','hugging','leaning','kneeling','crouching','lying','stretching','reaching','carrying','looking','facing','turning','falling','floating','dancing','fighting','climbing','riding')
  expr_keys=('smile','happy','sad','angry','crying','laughing','grin','wink','blush','embarrassed','serious','expressionless','pensive','nervous','worried','excited','peaceful','surprised','confused','tear','closed_eyes','open_mouth','closed_mouth','frown','smirk','shy')
  scene_keys=('street','city','forest','mountain','beach','sky','cloud','tree','garden','park','room','bedroom','kitchen','library','school','building','bridge','river','lake','ocean','indoors','outdoors','background','scenery','cafe','restaurant','bookstore','station','alley','field','harbor','desert','snow','rain','night','moonlight','starry','neon','interior','exterior','temple','shrine','castle','tower','village','town')
  cam_keys=('from_above','from_below','from_side','full_body','upper_body','lower_body','portrait','wide_shot','close-up','close_up','profile','cowboy_shot','eye-level','high_angle','low_angle','dutch_angle','overhead','fisheye','panoramic')
  if name in SAFE or True:
   # Only apply lexical stems to SAFE or any remaining general tag (category 0 / missing).
   if cat not in [1,3,4,5]:
    if any(k in name for k in cloth_keys):
     return 'clothing','词汇服装启发','lexical clothing heuristic'
    if any(k in name for k in action_keys):
     return 'action','词汇动作启发','lexical action heuristic'
    if any(k in name for k in expr_keys):
     return 'expression','词汇表情启发','lexical expression heuristic'
    if any(k in name for k in scene_keys):
     return 'scene','词汇场景启发','lexical scene heuristic'
    if any(k in name for k in cam_keys):
     return 'camera','词汇构图启发','lexical camera heuristic'
  return 'unclassified','未映射','no approved taxonomy mapping'
 def allowed(self,r,scope='all',source='all',hide_nsfw=True):
  if r['status']=='blocked':return False
  # scope=safe 已废弃：白名单只剩 699 条，选它等于把词库清空。
  # 一律折叠成「黑名单模式」：放行普通词与角色词，只排除 R18 / blocked。
  # pending 同理（旧客户端会发它），否则用户会掉进「只剩未审核词」的空洞。
  if scope in ('safe','pending'):scope='all';hide_nsfw=True
  if scope not in ['all','safe','r18','pending']:scope='all'
  if scope!='all' and r['status']!=scope:return False
  # 黑名单语义：默认隐藏 R18。scope 显式指定（safe/r18/pending）时以 scope 为准。
  if hide_nsfw and scope=='all' and r['status']=='r18':return False
  if source not in ['all','ffdkj','existing_community']:return False
  return source=='all' or source in r['sources']

 def browse_ok(self,r):
  """分类浏览门槛：热度 + 名字长度，过滤超长长尾组合词。搜索不走这里。"""
  if r.get('is_starter') or r.get('is_kaomoji') or r.get('is_curated'):return True
  if r['count']<self.min_count:return False
  return len(r['tag'])<=MAX_TAG_LEN
 def public(self,r,extra=None,fmt=None):
  fmt=fmt or {};badge=BADGE.get(r['status'],'')
  text=format_tag_text(r['tag'],bool(r.get('is_kaomoji')),fmt.get('underscore_to_space',True),fmt.get('escape_parentheses',False))
  out={'tag':r['tag'],'cn':(f"【{badge}】{r['cn']}" if badge else r['cn']),'translation':r['cn'],'src':'+'.join(r['sources']),
       'status':r['status'],'safety_basis':r['basis'],'category':r['category'],'semantic_group':r['main'],
       'semantic_main':r['main'],'semantic_sub':r['sub'],'semantic_sub_zh':(STARTER_META[r['sub']]['zh'] if r['main']=='starter' and r['sub'] in STARTER_META else r['sub']),'taxonomy_basis':r.get('taxonomy_basis',''),
       'post_count':r['count'],'badge':badge,'nsfw':r['status'] in ('r18','blocked'),'browse':bool(r.get('browse',True)),'text':text,'is_kaomoji':bool(r.get('is_kaomoji')),'is_starter':bool(r.get('is_starter'))}
  if extra:out.update(extra)
  return out
 def resolve_category_query(self,q):
  raw=str(q or '').strip();q=norm(raw);ql=raw.lower().strip()
  if not q and not ql:return None,None,'empty'
  # Exact main id
  if q in MAIN_META:return q,None,'main_id'
  # 起手式子分组的中文名也能直接当分类词用（人数与主体 / 画质与美学 …）。
  for _k,_v in STARTER_META.items():
   if norm(_v['zh'])==q or _v['zh']==raw:return 'starter',_k,'starter_sub_label'
  # Subcategory exact BEFORE main aliases so 上衣/下装 chips are not swallowed by clothing aliases.
  for (main,sub),rows in self.sub_index.items():
   if norm(sub)==q or sub==raw:return main,sub,'sub_exact'
  # Exact Chinese main label or aliases
  for mid,meta in MAIN_META.items():
   aliases=[meta['zh'],*meta['cn'],*meta['en'],mid]
   if any(norm(a)==q or a.lower()==ql for a in aliases):return mid,None,'main_alias'
  # Partial Chinese main match e.g. 衣服 -> clothing via alias contains
  for mid,meta in MAIN_META.items():
   for a in [meta['zh'],*meta['cn']]:
    if ql and (ql in a or a in raw):return mid,None,'main_partial'
  return None,None,'unknown'
 def diversify(self,rows,limit,offset):
  # Round-robin by subcategory so clothing is not all dresses.
  buckets=collections.OrderedDict()
  for r in rows:
   buckets.setdefault(r['sub'],[]).append(r)
  keys=list(buckets)
  ordered=[];i=0
  while any(buckets.values()):
   key=keys[i%len(keys)];i+=1
   if buckets[key]:ordered.append(buckets[key].pop(0))
  return ordered[offset:offset+limit]
 def normalize_mains(self,mains):
  if not mains:return None
  if isinstance(mains,str):mains=[mains]
  out=[]
  for m in mains:
   m=str(m).strip()
   if m in TOP_GROUPS:
    for x in TOP_GROUPS[m][1]:
     if x not in out:out.append(x)
   elif m in MAIN_META and m not in out:
    out.append(m)
  return out or None
 def search(self,q,scope='all',source='all',limit=15,offset=0,mode='precision',mains=None,hide_nsfw=True,fmt=None,subgroup=None):
  fmt=fmt or {}
  limit=max(1,min(100,int(limit)));offset=max(0,int(offset));mode='category' if str(mode).lower().startswith('cat') else 'precision'
  mains=self.normalize_mains(mains)
  key=(self.version,'search',mode,norm(q),scope,source,limit,offset,tuple(mains or ()),bool(hide_nsfw),bool(fmt.get('underscore_to_space',True)),bool(fmt.get('escape_parentheses',False)),subgroup or '')
  cached=self.cache.get(key)
  if cached is not None:return cached
  def in_mains(r):
   return (not mains) or r['main'] in mains
  if mode=='category':
   if subgroup:
    # 子分组浏览：前端 chip 传 starter:count 这种 id，直接列该子分组。
    grp,_,sname=subgroup.partition(':')
    if grp=='unclassified':
     rs=[r for r in self.rows.values() if r['main']=='unclassified' and r['browse'] and self.browse_ok(r) and self.allowed(r,scope,source,hide_nsfw)]
    else:
     rs=[r for r in self.sub_index.get((grp,sname),[]) if r['browse'] and self.browse_ok(r) and self.allowed(r,scope,source,hide_nsfw)]
    rs.sort(key=lambda r:(-r['count'],r['tag']))
    page=rs[offset:offset+limit]
    grp_zh=(STARTER_META[sname]['zh'] if grp=='starter' and sname in STARTER_META else sname)
    answer={'success':True,'mode':'category','matched':True,'match_basis':'subgroup','main':grp,'main_zh':MAIN_META.get(grp,{}).get('zh',grp),'sub':sname,'sub_zh':grp_zh,
            'total_available':len(rs),'offset':offset,'limit':limit,'has_more':(offset+len(page))<len(rs),
            'tags':[self.public(r,fmt=fmt) for r in page],'version':self.version,'mains':mains or [],'subgroup':subgroup}
    self.cache[key]=answer
    if len(self.cache)>160:self.cache.popitem(last=False)
    return answer
   main,sub,how=self.resolve_category_query(q)
   if not main and mains and not str(q or '').strip():
    rows=[]
    for mid in mains:
     rows.extend(r for r in self.main_index[mid] if self.allowed(r,scope,source,hide_nsfw))
    page=self.diversify(rows,limit,offset)
    has_more=(offset+len(page))<len(rows)
    top_zh=next((TOP_GROUPS[k][0] for k,v in TOP_GROUPS.items() if v[1]==mains or set(v[1])==set(mains)), None)
    answer={'success':True,'mode':'category','matched':True,'match_basis':'mains_filter','main':mains[0],'main_zh':top_zh or MAIN_META.get(mains[0],{}).get('zh',mains[0]),'sub':None,
            'total_available':len(rows),'offset':offset,'limit':limit,'has_more':has_more,'tags':[self.public(r,fmt=fmt) for r in page],'version':self.version,'mains':mains,
            'note':'R18 tags may appear inside this semantic category with badge; optional scope filter is independent.'}
    self.cache[key]=answer
    if len(self.cache)>160:self.cache.popitem(last=False)
    return answer
   if not main and str(q or '').strip():
    # 分类内文本匹配：选了「人物」再输 blue_archive 时，不能因为不是分类名就报「未识别」。
    # 走子串匹配，让 mika_(blue_archive) 这类带作品后缀的角色词也能命中。
    qn=norm(q)
    pool=[]
    if mains:
     for mid in mains:pool.extend(self.main_index.get(mid,[]))
    else:
     pool=[r for r in self.rows.values() if r['browse'] and r['main']!='unclassified']
    found=[]
    for r in pool:
     if not self.allowed(r,scope,source,hide_nsfw):continue
     n=r['tag'];trans=r['_terms']
     if n==qn:rank=0
     elif qn in trans:rank=1
     elif n.startswith(qn):rank=2
     elif qn in n:rank=3
     elif any(qn in x for x in trans):rank=4
     else:continue
     found.append((rank,-r['count'],n,r))
    found.sort(key=lambda x:x[:3])
    tags=[self.public(x[3],fmt=fmt) for x in found[offset:offset+limit]]
    mid0=mains[0] if mains else None
    answer={'success':True,'mode':'category','matched':True,'match_basis':'text_in_category','main':mid0,'sub':None,
            'main_zh':(next((TOP_GROUPS[k][0] for k,v in TOP_GROUPS.items() if v[1]==mains or set(v[1])==set(mains)),None) or MAIN_META.get(mid0,{}).get('zh',mid0)) if mid0 else '全部',
            'total_available':len(found),'offset':offset,'limit':limit,'has_more':(offset+len(tags))<len(found),
            'tags':tags,'version':self.version,'mains':mains or [],
            'note':'分类内文本匹配（子串，按相近度与热度排序）；不是分类名时会走这条路径。'}
    self.cache[key]=answer
    if len(self.cache)>160:self.cache.popitem(last=False)
    return answer
   if not main:
    answer={'success':True,'mode':'category','matched':False,'reason':'no_category_mapping','message':'未识别为已知分类。可改用精准搜索，或尝试：服装/动作/表情/背景/发型/镜头等。','tags':[],'version':self.version}
    self.cache[key]=answer;return answer
   if mains and main not in mains:
    answer={'success':True,'mode':'category','matched':False,'reason':'outside_filter','message':'该分类不在当前限定范围内。','tags':[],'version':self.version,'mains':mains}
    self.cache[key]=answer;return answer
   rows=[r for r in (self.sub_index[(main,sub)] if sub else self.main_index[main]) if self.allowed(r,scope,source,hide_nsfw) and in_mains(r)]
   page=self.diversify(rows,limit,offset)
   has_more=(offset+len(page))<len(rows)
   answer={'success':True,'mode':'category','matched':True,'match_basis':how,'main':main,'main_zh':MAIN_META[main]['zh'],'sub':sub,
           'total_available':len(rows),'offset':offset,'limit':limit,'has_more':has_more,'tags':[self.public(r,fmt=fmt) for r in page],'version':self.version,
           'note':'R18 tags may appear inside this semantic category with badge; optional scope filter is independent.'}
   self.cache[key]=answer
   if len(self.cache)>160:self.cache.popitem(last=False)
   return answer
  # Precision: concrete tag ranking, never silently expand into category browse.
  qn=norm(q);found=[]
  if not qn:
   answer=[];self.cache[key]=answer;return answer
  for n,r in self.rows.items():
   if not self.allowed(r,scope,source,hide_nsfw) or not in_mains(r):continue
   trans=r['_terms']
   if n==qn:rank=0
   elif qn in trans:rank=1
   elif n.startswith(qn):rank=2
   elif any(x.startswith(qn) for x in trans):rank=3
   elif qn in n:rank=4
   elif any(qn in x for x in trans):rank=5
   else:continue
   found.append((rank,-r['count'],n,r))
  found.sort(key=lambda x:x[:3]);tags=[self.public(x[3],fmt=fmt) for x in found[offset:offset+limit]]
  answer={'success':True,'mode':'precision','matched':True,'tags':tags,'total_ranked_estimate':len(found),'offset':offset,'limit':limit,'has_more':(offset+len(tags))<len(found),'version':self.version,'mains':mains or []}
  # Backward compatible list form still available via .get('tags') for old clients.
  self.cache[key]=answer
  if len(self.cache)>160:self.cache.popitem(last=False)
  return answer
 def groups_api(self,scope='all',source='all',hide_nsfw=True):
  # Semantic mains for drawer; R18 is not a main.
  out=[]
  for mid in MAIN_ORDER:
   rows=[r for r in self.main_index[mid] if r['browse'] and self.browse_ok(r) and self.allowed(r,scope,source,hide_nsfw)]
   if not rows:continue
   subs=sorted({r['sub'] for r in rows})
   out.append({'id':mid,'name':MAIN_META[mid]['zh'],'sub_count':len(subs),'color':'#888','uuid':mid,'tag_count':len(rows)})
   unknown=[r for r in self.rows.values() if r['main']=='unclassified' and r['browse'] and self.browse_ok(r) and self.allowed(r,scope,source,hide_nsfw)]
  if unknown:out.append({'id':'unclassified','name':'未映射/待语义分类','sub_count':1,'color':'#666','uuid':'unclassified','tag_count':len(unknown)})
  return out
 def subgroups_api(self,group,scope='all',source='all',hide_nsfw=True):
  if group=='unclassified':
   n=sum(1 for r in self.rows.values() if r['main']=='unclassified' and r['browse'] and self.browse_ok(r) and self.allowed(r,scope,source,hide_nsfw))
   return [{'id':'unclassified:all','name':'待映射（未归类）','tag_count':n,'group_id':'unclassified'}] if n else []
  if group not in MAIN_META:return []
  buckets=collections.Counter()
  for r in self.main_index[group]:
   if r['browse'] and self.browse_ok(r) and self.allowed(r,scope,source,hide_nsfw):buckets[r['sub']]+=1
  if group=='starter':
   order={s:i for i,s in enumerate(STARTER_ORDER)}
   items=sorted(buckets.items(), key=lambda x:order.get(x[0],99))
   return [{'id':group+':'+sub,'name':STARTER_META.get(sub,{}).get('zh',sub),'tag_count':n,'group_id':group} for sub,n in items]
  return [{'id':group+':'+sub,'name':sub,'tag_count':buckets[sub],'group_id':group} for sub,_ in sorted(buckets.items(), key=lambda x:(-x[1],x[0]))]
 def tags_api(self,subgroup,scope='all',source='all',limit=200,offset=0,hide_nsfw=True,fmt=None):
  fmt=fmt or {}
  group,sep,sub=subgroup.partition(':')
  if not sep:return []
  limit=min(500,max(1,int(limit)));offset=max(0,int(offset))
  if group=='unclassified':
   rs=[r for r in self.rows.values() if r['main']=='unclassified' and r['browse'] and self.browse_ok(r) and (sub in ('all','') or r['status']==sub) and self.allowed(r,scope,source,hide_nsfw)]
   rs.sort(key=lambda r:(-r['count'],r['tag']))
  else:
   rs=[r for r in self.sub_index.get((group,sub),[]) if r['browse'] and self.browse_ok(r) and self.allowed(r,scope,source,hide_nsfw)]
   rs.sort(key=lambda r:(-r['count'],r['tag']))
  page=rs[offset:offset+limit]
  return [{'id':r['tag'],'text':r['tag'],'desc':' · '.join(x for x in (BADGE.get(r['status'],''),r['cn'],r['sub']) if x),'status':r['status'],'semantic_main':r['main'],'semantic_sub':r['sub'],'nsfw':r['status'] in ('r18','blocked'),'text':format_tag_text(r['tag'],bool(r.get('is_kaomoji')),fmt.get('underscore_to_space',True),fmt.get('escape_parentheses',False)),'is_kaomoji':bool(r.get('is_kaomoji')),'post_count':r['count']} for r in page]
 def random_api(self,scope='all',source='all',rng=None,main=None,hide_nsfw=True,fmt=None):
  if main and main in self.main_index:rs=[r for r in self.main_index[main] if self.allowed(r,scope,source,hide_nsfw)]
  else:rs=[r for r in self.rows.values() if self.allowed(r,scope,source,hide_nsfw)]
  return self.public((rng or random).choice(rs),fmt=fmt) if rs else None
