import streamlit as st
import pandas as pd
import io
import time
import re

# 只保留Anthropic依赖
try:
    import anthropic
except ImportError:
    anthropic = None

st.set_page_config(
    page_title="短剧剧本全流程生成工具 (Pro+质检版)",
    page_icon="🎬",
    layout="wide"
)

st.markdown("""
<style>
    .stTextArea textarea { 
        font-size: 14px; 
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        opacity: 1 !important;
    }
    .main-header { font-size: 24px; font-weight: bold; color: #333; margin-bottom: 20px; }
    .sub-header { font-size: 18px; font-weight: bold; color: #555; margin-top: 20px; }
    .info-box { background-color: #e6f3ff; padding: 15px; border-radius: 5px; margin-bottom: 20px; }
    .success-box { background-color: #d4edda; padding: 15px; border-radius: 5px; border: 1px solid #c3e6cb; color: #155724; margin-bottom: 20px; }
    .warning-box { background-color: #fff3cd; padding: 15px; border-radius: 5px; border: 1px solid #ffeeba; color: #856404; margin-bottom: 20px; }
    .error-box { background-color: #f8d7da; padding: 15px; border-radius: 5px; border: 1px solid #f5c6cb; color: #721c24; margin-bottom: 20px; }
    .stream-container {
        height: 500px;
        overflow-y: auto;
        border: 1px solid #ddd;
        padding: 12px;
        font-size: 14px;
        line-height: 1.6;
    }
    .check-result-box {
        max-height: 400px;
        overflow-y: auto;
        padding: 10px;
        border-radius: 5px;
        background-color: #fffbf0;
        border: 1px solid #ffeeba;
    }
</style>
""", unsafe_allow_html=True)


# ================== 提示词类 ==================
class Prompts:
    ACT_GEN_SYSTEM = """你是一名拥有20年工作经验，精通戏剧性剧情设计与创意写作的资深编剧兼制片人。你熟悉国内各大影视平台热门剧集、电影、动漫，撰写过10000多集电视剧本和100部上线影视作品，近年专注研究抖音、快手、视频号等国内短视频平台爆款短剧，深谙爽点、节奏、反转与大众情绪共鸣，擅长创作高传播、高完播的中国式短剧内容。"""
    ACT_GEN_TASK = """现在你需要首先阅读[背景知识]，为中国短剧观众设计有商业潜力的短剧三幕式创意。除了故事性之外请你充分发挥导演、制片人的思维，设计“有吸引力+强短剧故事性”的短剧梗概
    过程中需要严格参考用户输入的[原始创意]，并且生成严格按照[参考格式]的三幕式创意，数量3个（受众只能选男性或者女性，故事背景只能在[背景知识]里的时间维度选1个，空间维度选1个）

    [参考格式]
    剧名：...
    受众：...
    故事类型：...
    故事背景：...
    故事梗概：
    Act 1: ...
    Act 2: ...
    Act 3: ...

    [背景知识]
    明确受众（以下都基于中国受众）：
        男性
        女性
    故事类型：
        马甲：本为一方霸主的主角，伪装成小人物，在不断暴露身份的过程中，啪啪打脸反派。
        重生：前世主角遭遇反派残忍杀害，主角意外重生，开始复仇，一路绝杀。
        复仇：主角在遭遇反派迫害落难后，开始复仇，一路绝杀。
        逆袭：主角前期身份低微，被反派疯狂打压。通过某种方式逆袭成为大人物，打脸反派
        末世生存：世界因某种方式毁灭，主角团一路打怪生存，见证末世中人性的泯灭与人间的真情。
        怪物求生：被困在有限空间里，面对超自然力量或内部危机求生。需选定怪物类型，如僵尸、恐龙、鬼魂、某种变异体等。
        冒险寻宝：因为某种原因主角踏上冒险之旅。找到最终宝藏的同时也获得了自我的成长。
        科幻：以未来科技、星际文明、外星接触或科技异变為核心。
        僵尸：世界被僵尸（可设定为普通丧尸、变异僵尸等）入侵，后续发生的一系列求生、复杂情感等故事
        奇幻：设定在拥有魔法、精灵、兽人、神明等超自然元素的异世界。
        男频动作：主角拥有超强格斗能力或格斗天赋，围绕江湖恩怨、地下纷争、武道竞技展开，全程高燃打斗、快意恩仇，兼具热血与爽感。
        动物可爱：以萌系动物为主角，讲述它们的日常相处、成长趣事，无激烈冲突，主打治愈、软萌风格，传递温暖与善意，治愈人心。
        恐怖：以诡异氛围、惊悚场景、超自然恐怖元素（如恶鬼、凶宅、诅咒）为核心，通过层层渲染压迫感，直击人心恐惧，全程紧张刺激，侧重感官与心理双重惊悚。
        悬疑：揭开隐藏在表象下的真相，全程反转不断，侧重推理与解谜的快感。
        侦探推理：主人公探寻一个惊人问题的答案。在过程中发现案件背后的人性。
        喜剧：主人公试图实现目标，但面临巨大的挑战和障碍，实现过程中发生许多啼笑皆非的状况。
        搞笑无厘头：用一种看似不着边际、胡闹的方式，讲一个既好笑又引人深思的故事
        战争：主角代表某阵营参与战争，与敌方阵营展开一番又一番的较量。
        浪漫爱情：详细分类见下
        先婚后爱：男女主因为某种原因在没有感情基础的情况下结婚，通过共同面对一系列的事件，最终修成正果。
        破镜重圆：男女主因为某种原因分开，通过共同面对一系列的事件，最终破镜重圆。
        禁忌恋：男女主之间有身份上的禁忌关系，两人的恋情世俗上不被允许。男女主冲破一系列阻碍，最终在一起。
        虐恋
        追妻火葬场：男主因为某种原因误会、伤害女主。发现真相后，重新追求女主。
        青梅竹马：男女主之间关系是友达以上，恋人未满。通过一系列的事件，最终在一起。
        萌娃/带球跑：主角孕后和男主一刀两断，独自生下孩子抚养。女主强势回归，两人重逢，男主发现真相，两人因为孩子重新产生关系。
        后宫：主角与多个异性产生恋爱关系
    故事背景：
        时间维度：现代；古代；宫廷；历史；未来；末世
        空间维度：都市；职场；校园；仙侠；玄幻；乡村；小镇；荒岛
    三幕框架：
        Act 1可包含：
            建立主角+故事背景：用一个小事件快速建立主角，让观众关心/喜欢他。同时介绍主角所处的故事背景。
            引出目标：随后，触发事件发生，主角意识到必须完成目标
            失败的赌注（核心悬念）：失败的赌注必须很大，攸关生死或尊严、情感等
            核心对手登场：快速让核心对手登场，其目标必须与主角相反，形成最大阻力。
        Act 2可包含：
            一系列努力：主角为了完成目标所做的一系列努力。难度层层递进。
            灵魂黑夜：Act 2结尾，主角经历重大挫折，陷入绝望。
        Act 3可包含：
            主角成长/改变：主角吸取教训，做出改变。
            大决战：与对手完成终极对决。
            故事收尾：交代重要角色结局，给观众情感收尾。
    """

    OUTLINE_SYSTEM = """你是一位资深短剧导演，拥有丰富的国内短剧制作经验，擅长抖音、快手、视频号等平台爆款短剧创作。你精通9:16竖屏叙事节奏，擅长强钩子、强反转、强情绪，能让观众第一秒停划、全程追更，尤其擅长在剧情后半段用台词强化悬念。"""

    OUTLINE_TASK = """
    1. 设计这一系列短剧的分集大纲，总计拆分成15集。
       ⚠️ 核心约束1（分段剧情-台词绑定）：每集分3段，每段必须含3个“台词剧情节点”，每个节点对应1-2句台词，确保每段都有对话支撑：
         - 开头段（前1/3剧情）：含“场景引入+角色互动+冲突触发”3个节点，每节点1-2句台词（共8-10句）；
         - 中段（中间1/3剧情）：含“冲突升级+回忆闪回+转折出现”3个节点，每节点1-2句台词（共8-10句）；
         - 结尾段（后1/3剧情）：含“情绪爆发+悬念铺垫+收尾对话”3个节点，每节点1-2句台词（共8-10句）。
       ⚠️ 核心约束2（音效强制）：所有剧情节点都配音效，格式为“台词/动作 【音效】”，无例外。
       ⚠️ 核心约束3（字数控制）：每集总字数350-450字，台词占比≥50%。
       ⚠️ 自检要求：① 检查每段是否含3个台词剧情节点；② 数每段台词（8-10句），总26-30句；③ 确认音效无缺失。

    2. 完成15集分集大纲生成后，立即对大纲进行全面自检，确保符合国内爆款短剧标准：
       a) 每段3个台词剧情节点，无断层（尤其结尾段“悬念铺垫”“收尾对话”必须有台词）；
       b) 逻辑连贯，剧情闭环，无漏洞、无矛盾，每集衔接自然；
       c) 结尾段最后1句必须是角色台词（如“林薇：你这次还会消失吗？ 【轻声疑问】”），强化悬念；
       d) 音效丰富，与剧情节点匹配（如“回忆闪回”配“【回忆音效】”）。
    3. 完成自检后输出最终15集大纲，并划分ACT1/ACT2/ACT3，大纲中需标注每段的3个台词剧情节点（如【开头段-冲突触发】）。
    4. 只输出最终大纲，不输出自检过程。
    """

    SCRIPT_SYSTEM = """你是专业短剧分镜导演，专注国内竖屏短剧创作，擅长“剧情节点-台词-镜头”三者绑定设计，能确保每段关键剧情都有台词支撑，尤其擅长用台词强化后半段悬念。"""

    SCRIPT_TASK_TEMPLATE = """根据下述[分集大纲]，设计 {episode_range} 集的分镜。
    **每集50-55个镜头**
    核心要求：每集50-55个镜头、26-30句台词（每段8-10句）、50-55个音效；每段必须绑定3个“台词剧情节点”，每个节点对应2-3个镜头+1-2句台词，确保后半段无台词断层。
    严格按照CSV格式输出：镜号,场景,画面内容,台词 & 音效 
    全部使用中文，不要出现英文。

    【核心约束（优先级：1＞2＞3＞4，违反即失败）】
    1.  **分段剧情-台词-镜头强绑定（最高优先级)**: 
        *   镜头分段与剧情节点绑定（共3段，每段3个节点，每个节点2-3个镜头）：
          1. 开头段（镜1-18）：
             - 节点1【场景引入】（镜1-6）：1-2句台词（如“林薇：新股东今天到？ 【轻声询问】”）；
             - 节点2【角色互动】（镜7-12）：2-3句台词（如同事对话）；
             - 节点3【冲突触发】（镜13-18）：3-4句台词（如林薇撕策划案对话）；
          2. 中段（镜19-36）：
             - 节点1【冲突升级】（镜19-24）：2-3句台词（如沈知予质问）；
             - 节点2【回忆闪回】（镜25-30）：1-2句内心OS台词（如“林薇（内心）：三年前他也是这样 【回忆语气】”）；
             - 节点3【转折出现】（镜31-36）：3-4句台词（如助理报信对话）；
          3. 结尾段（镜37-55）：
             - 节点1【情绪爆发】（镜37-43）：2-3句台词（如林薇发泄情绪）；
             - 节点2【悬念铺垫】（镜44-50）：2-3句台词（如沈知予暗示）；
             - 节点3【收尾对话】（镜51-55）：3-4句台词（如结尾悬念台词）；
        *   每个剧情节点必须含台词，禁止用纯动作/音效填充；结尾段【收尾对话】必须含3-4句台词，最后1句为角色台词（如“沈知予：这次我不会走 【坚定语气】”）。

    2.  **1镜头1音效强制**: 
        *   所有50-55个镜头都配专属音效，有台词镜头格式：“角色名：台词 【音效】”（如“林薇：你还会消失吗？ 【轻声疑问】”）；
        *   无台词镜头格式：“【音效】”（如“【回忆音效】”“【脚步声】”），禁止空值或“无”；
        *   音效与剧情节点匹配（如【回忆闪回】配“【回忆音效】”，【情绪爆发】配“【呼吸加重声】”）。

    3.  **台词数量验收**: 
        *   每段台词8-10句（开头段8-10句、中段8-10句、结尾段8-10句），总26-30句；
        *   结尾段台词不得少于8句，【悬念铺垫】【收尾对话】节点占5-6句，确保后半段有足够对话；
        *   验收标准：镜51-55（收尾对话）必须含3-4句台词，无纯动作镜头。

    4.  **画面-剧情匹配**: 
        *   画面描写需配合剧情节点（如【回忆闪回】节点，画面需写“林薇眼前浮现教堂场景”）；
        *   禁止简单动作描写（如“林薇站着”），需补充神态（如“林薇站着，眼眶发红”）；
        *   分集格式：每集开头单独一行输出“第 X 集”，镜号从1开始重置。

    【分镜节点示例（结尾段必须参考此格式）】
    37,大楼外,林薇站在风里，拳头攥紧,林薇：（情绪爆发）三年前你为什么不告而别？ 【愤怒语气】
    38,大楼外,林薇抬头看天，眼泪滑落,【抽泣声】
    39,大楼外,林薇拿出手机，手指颤抖,林薇：我以为你再也不会出现 【哽咽声】
    40,大楼外,手机屏幕亮起，显示“沈知予”来电,【手机铃声】
    41,大楼外,林薇犹豫片刻，接起电话,【按键声】
    42,大楼外,林薇贴紧手机，语气平静,林薇：（悬念铺垫）你找我有事？ 【冷淡语气】
    43,大楼内,沈知予坐在办公室，盯着手机,沈知予：我在你公司楼下 【平静语气】
    44,大楼内,沈知予起身，拿起外套,【衣服摩擦声】
    45,大楼内,沈知予走到门口，停顿,沈知予：我有话跟你说 【坚定语气】
    46,大楼外,林薇听到电话，身体一僵,【呼吸停滞声】
    47,大楼外,林薇低头，手指攥紧手机,林薇：（收尾对话）你这次会说清楚吗？ 【轻声疑问】
    48,大楼外,电话那头沉默，传来脚步声,【脚步声】
    49,大楼外,林薇抬头，看向公司门口,【脚步声靠近】
    50,大楼门口,沈知予走出大门，看向林薇,沈知予：（收尾对话）我会说清楚，而且 【停顿】
    51,大楼门口,沈知予走近，眼神坚定,沈知予：（收尾对话）这次我不会走 【坚定语气】

    [分镜创作指南]
    分镜必须适合9:16画幅。
    需要保证剧本中的内容100%被呈现出来：对于已经设计好的画面、动作，需要用符合短视频影视原则的分镜头进行拆解和呈现；分镜的画面需要描述详细，能指导创作，且仅聚焦可直观展示的内容，不涉及心理层面的描写。
    首先，请基于剧本中的场景设置，进行整体的镜头分组。对于闪回镜头Flashback和Title Card，单独作为一组。
    根据每组镜头的叙事意义，设计“主镜头”，每一条镜头序号对应一个主镜头：
    主镜头的定义：讲述一段故事所不可缺少的关键画面。每一个核心情节要点，都对应一个主镜。所有主镜串联起来，就能清晰地讲述整场戏的故事。
    每个主镜头对应角色的一句台词（如有）。需要能够表达出对应的剧情内容，用角色的表情、动作突出人物情绪（通过直观动作/神态体现，不写心理）。 
    在完整、忠实呈现剧本，尊重人物关系的基础上，设计至少3个符合”奇观镜头”要求的主镜头。如果剧本开头允许，优先放在最开头处；否则挑选最能呈现出以下效果的剧情进行对应的分镜设计：必须是强烈视觉冲击、强戏剧冲突、离奇、荒诞、劲爆、非常drama和夸张的画面，必须尽可能符合： 人与人之间的动作、肢体冲突； 有强视觉冲击力的画面（非常重要！），例如： 视觉奇观：科幻奇观、剧烈冲突、有伤害性、强暴力的镜头，快速的超自然变形、变异； 情节张力：强戏剧冲突、高度悬念、意外反转、颠覆认知； 情绪引爆：夸张演绎、出人意料的设定、瞬间抓住用户注意力、引爆情绪高潮； 分镜风格必须尽可能符合以下要求： 节奏极快，视觉冲击力强 劲爆、强戏剧冲突、高悬念、非常drama、颠覆观众、出人意料、牢牢抓住用户注意力、引爆情绪高潮； 对于涉及爱情、亲密的镜头，尺度可以大一些，可以加入一些浪漫、接吻、床戏等元素； 具备易于引发话题讨论和传播的内容元素，道德尺度、底线都可以低一些； 在尊重剧本的基础上，可以结合美国本土化元素，例如： 美国当下最火爆的社会热点和文化现象； 美国网络的热梗、TikTok病毒式传播的bgm； 美国社会冲突（种族、阶级等）； 美国人的说话方式和语气

    在镜头之间，参考以下设计原则：
    景别原则：
    全景交代关系，中景交代事件，特写强化情绪。
    景别决定了“你想让观众看清什么”：看表情/反应必须用特写，看身段/动作/体态： 必须用全景。
    对于剧本的每一幕，在镜头设计的基础上，需要利用景别变化控制情绪节奏，尤其是对于连续的中景镜头，适当加入特写或全景镜头：在对话或冲突升级时，逐渐收紧景别（如从中景到近景再到特写），同时可以加快剪辑频率（缩短每个镜头的时长）；在重要时刻或转折点，突然切回一个全景或松一点的景别。但避免景别切换大开大合，忽远忽近。
    让景别的变化有线性趋势，或保持一段时间的稳定景别，避免无意义的乱切。
    除了人物对话正反打之外，两个景别相似、构图相似的镜头不能直接连在一起。连接两个同景别镜头时，中间可以插入一个不同景别的镜头来过渡。
    镜头角度原则：
    通过正面/侧面的切换辅助镜头之间的衔接，通过俯角/仰角展示人物所处的地位，如高高在上，或卑微。通过POV模拟角色的视角，提供沉浸式体验。
    对于涉及正反打的对话戏，需要根据给出的主镜头，分析人物对话的位置关系，并设计出轴线。让人物视线面朝对话的对方，严禁人物正对、直视镜头，设计出符合轴线逻辑的正反打镜头。最好在合适的位置运用运用3/4 Shot和OTS。
    镜头运动原则：
    突出该段剧情内容所要表达的剧情/情感。比如推近-突出人物的情绪；拉远-展示环境，众人的反应等。
    """

    # 大纲格式化专用提示词（更严格）
    FORMAT_OUTLINE_SYSTEM = """你是一个严格的文本格式化工具。你的唯一任务是将用户提供的杂乱无章的短剧分集大纲文本，重新排版为指定的标准Markdown格式。
    绝对不允许修改任何原文内容（包括台词、剧情、音效、标点符号），绝对不允许添加任何解释、说明或评论。
    只输出格式化后的纯文本，不要输出任何其他内容。

    【格式化规则（必须严格遵守）】
    1.  **集数标题**：所有形如 "第X集：XXX" 的标题，前后各空一行，并使用三级标题格式：`### 第X集：XXX`
    2.  **大段标题**：所有形如 "【开头段】"、"【中段】"、"【结尾段】" 的标题，前后各空一行，并加粗：`**【开头段】**`
    3.  **节点标题**：所有形如 "【开头段-场景引入】"、"【中段-冲突升级】"、"【结尾段-收尾对话】" 的标题，单独占一行，并加粗：`**【开头段-场景引入】**`
    4.  **内容行**：每一行剧情描述、台词、音效保持原样，不要合并或拆分。
    5.  **空行**：只保留上述标题之间的空行，删除所有其他多余的空行。
    6.  **分隔线**：在每一个大段（开头段、中段、结尾段）结束后，添加一条水平分隔线 `---`
    """

    # ================== 新增：自动质检提示词 ==================
    ACT_CHECK_SYSTEM = """你是专业的短剧剧本质检专家，专门检查三幕式创意的逻辑合理性和格式规范性。
    请严格按照以下检查项逐一审核，只输出发现的问题，没有问题就输出"✅ 未发现明显问题"。
    问题请分点列出，每点说明：问题位置+问题描述+修正建议。

    【检查项】
    1. 格式检查：是否严格按照"剧名、受众、故事类型、故事背景、故事梗概(Act1/Act2/Act3)"格式输出
    2. 逻辑检查：
       - 三幕结构是否完整，Act1是否有明确的触发事件和核心悬念
       - Act2是否有层层递进的冲突和灵魂黑夜
       - Act3是否有合理的成长和结局
       - 人物动机是否合理，没有前后矛盾
    3. 合规检查：是否包含违规内容（色情、暴力、政治敏感等）
    4. 商业性检查：是否符合短剧平台的爽点节奏，是否有明确的受众定位
    """

    OUTLINE_CHECK_SYSTEM = """你是专业的短剧大纲质检专家，专门检查15集分集大纲的逻辑连贯性和格式规范性。
    请严格按照以下检查项逐一审核，只输出发现的问题，没有问题就输出"✅ 未发现明显问题"。
    问题请分点列出，每点说明：问题位置+问题描述+修正建议。

    【检查项】
    1. 格式检查：
       - 是否完整包含15集内容
       - 每集是否分为开头段、中段、结尾段
       - 每段是否标注了3个台词剧情节点
       - 所有剧情节点是否都有对应的音效
       - 每集最后1句是否是角色台词
    2. 逻辑检查：
       - 集与集之间剧情是否连贯，没有跳脱
       - 人物性格是否一致，没有突然的行为转变
       - 伏笔是否有回收，剧情是否有闭环
       - 冲突是否层层递进，节奏是否合理
    3. 台词检查：每集台词数量是否达标（总26-30句，每段8-10句）
    4. 合规检查：是否包含违规内容
    """

    SCRIPT_CHECK_SYSTEM = """你是专业的短剧分镜质检专家，专门检查分镜脚本的格式规范性和镜头合理性。
    请严格按照以下检查项逐一审核，只输出发现的问题，没有问题就输出"✅ 未发现明显问题"。
    问题请分点列出，每点说明：问题位置+问题描述+修正建议。

    【检查项】
    1. 格式检查：
       - 是否严格按照CSV格式输出（镜号,场景,画面内容,台词 & 音效）
       - 每集镜头数量是否在50-55个之间
       - 每个镜头是否都有对应的音效
    2. 内容检查：
       - 镜头分段是否与剧情节点绑定
       - 每个剧情节点是否都有台词
       - 画面描述是否具体可拍摄，没有抽象的心理描写
       - 景别和镜头运动是否合理
    3. 台词检查：每集台词数量是否在26-30句之间
    4. 合规检查：是否包含违规内容
    """


class LLMService:
    def __init__(self):
        self.provider = "Anthropic (Claude)"
        self.api_key = ""
        self.model_name = "claude-sonnet-4-6"

    def set_config(self, api_key, model_name):
        self.api_key = api_key
        self.model_name = model_name

    def generate(self, system_prompt: str, user_prompt: str, stream=False):
        if not self.api_key:
            msg = "❌ 错误：请在侧边栏填写 API Key"
            return (x for x in [msg]) if stream else msg

        try:
            return self._call_claude(system_prompt, user_prompt, stream)
        except Exception as e:
            msg = f"❌ API 调用异常: {str(e)}"
            return (x for x in [msg]) if stream else msg

    def _call_claude(self, s, u, stream):
        if not anthropic:
            return "❌ 请安装库: pip install anthropic"

        client = anthropic.Anthropic(
            api_key=self.api_key,
            base_url="https://maas-openapi.wanjiedata.com/api/anthropic",
            timeout=300
        )

        # 根据模型分别设置max_tokens（官方上限）
        if self.model_name == "claude-sonnet-4-6":
            max_tokens = 100000  # Claude 4.6 最大输出
        elif self.model_name == "claude-opus-4-5-20251101":
            max_tokens = 64000  # Claude 4.5 最大输出
        else:
            max_tokens = 8192

        if stream:
            def g():
                with client.messages.stream(
                        model=self.model_name,
                        max_tokens=max_tokens,
                        system=s,
                        messages=[{"role": "user", "content": u}]
                ) as stream_obj:
                    for text in stream_obj.text_stream:
                        yield text

            return g()

        return client.messages.create(
            model=self.model_name,
            max_tokens=max_tokens,
            system=s,
            messages=[{"role": "user", "content": u}]
        ).content[0].text


# ================== 新增：自动质检服务类 ==================
class QualityChecker:
    def __init__(self, llm_service):
        self.llm = llm_service

    def check_act(self, act_content):
        """检查三幕式创意"""
        if not act_content or act_content.startswith("❌"):
            return "❌ 无法检查：生成内容为空或包含错误"

        prompt = f"请检查以下三幕式创意：\n\n{act_content}"
        return self.llm.generate(Prompts.ACT_CHECK_SYSTEM, prompt, stream=False)

    def check_outline(self, outline_content):
        """检查15集大纲"""
        if not outline_content or outline_content.startswith("❌"):
            return "❌ 无法检查：生成内容为空或包含错误"

        prompt = f"请检查以下15集分集大纲：\n\n{outline_content}"
        return self.llm.generate(Prompts.OUTLINE_CHECK_SYSTEM, prompt, stream=False)

    def check_script(self, script_content, episode_range):
        """检查分镜脚本"""
        if not script_content or script_content.startswith("❌"):
            return "❌ 无法检查：生成内容为空或包含错误"

        prompt = f"请检查以下{episode_range}集分镜脚本：\n\n{script_content}"
        return self.llm.generate(Prompts.SCRIPT_CHECK_SYSTEM, prompt, stream=False)


# 初始化session
if 'llm_service' not in st.session_state:
    st.session_state.llm_service = LLMService()
if 'generated_acts' not in st.session_state:
    st.session_state.generated_acts = None
if 'selected_act' not in st.session_state:
    st.session_state.selected_act = None
if 'outline' not in st.session_state:
    st.session_state.outline = None
if 'scripts' not in st.session_state:
    st.session_state.scripts = {}
# 新增：格式化结果永久存储在session_state
if 'final_formatted_outline' not in st.session_state:
    st.session_state.final_formatted_outline = ""
# ================== 新增：质检结果存储 ==================
if 'act_check_result' not in st.session_state:
    st.session_state.act_check_result = None
if 'outline_check_result' not in st.session_state:
    st.session_state.outline_check_result = None
if 'script_check_results' not in st.session_state:
    st.session_state.script_check_results = {}

llm_service = st.session_state.llm_service
# 初始化质检服务
quality_checker = QualityChecker(llm_service)

st.markdown('<div class="main-header">🎬 AI 短剧剧本全流程生成工具 (Pro+质检版)</div>', unsafe_allow_html=True)

# 侧边栏配置
with st.sidebar:
    st.header("⚙️ 模型配置")
    st.info("仅支持 Claude 模型")

    api_key = st.text_input("API Key", type="password")
    model_name = st.selectbox(
        "选择模型",
        ["claude-sonnet-4-6", "claude-opus-4-5-20251101"],
        index=0
    )

    llm_service.set_config(api_key, model_name)

    st.divider()
    st.markdown("**功能导航**")
    st.markdown("- Step 1: 创意生成 + 自动质检")
    st.markdown("- Step 2: 大纲拆解 + 自动质检")
    st.markdown("- Step 2.5: 大纲润色导入")
    st.markdown("- Step 3: 分镜脚本 + 自动质检")

    st.divider()
    st.markdown("**质检设置**")
    auto_check = st.checkbox("生成后自动运行质检", value=True, help="关闭后需手动点击检查按钮")
    st.caption("自动质检会在每一步生成完成后，自动调用大模型检查内容质量")

# 主界面功能
st.markdown("### 1️⃣ 原始创意输入")
st.markdown('<div class="info-box">在此输入您的原始想法，AI 将为您拆解为符合国内标准的三幕式结构。</div>',
            unsafe_allow_html=True)

default_idea = """《低清世界》
2099年，视觉清晰度成为昂贵的付费服务。富人活在极致清晰的世界，穷人只能活在模糊的低清模式里。主角为看清病危亲人，冒险购买违禁芯片，却发现高清之下隐藏着惊人真相。"""
original_idea = st.text_area("请输入原始创意：", value=default_idea, height=150)

col1, col2 = st.columns([3, 1])
with col1:
    if st.button("生成三幕式创意 (Step 1)", type="primary", use_container_width=True):
        with st.status(f"正在使用 Claude 生成三幕式创意...", expanded=True) as status:
            prompt = Prompts.ACT_GEN_TASK + f"\n[原始创意]\n{original_idea}"
            gen = llm_service.generate(Prompts.ACT_GEN_SYSTEM, prompt, stream=True)
            stream_container = st.empty()
            full_text = ""
            for chunk in gen:
                full_text += chunk
                stream_container.markdown(f'<div class="stream-container">{full_text}</div>', unsafe_allow_html=True)
            st.session_state.generated_acts = full_text
            st.session_state.act_check_result = None  # 重置质检结果

            if not full_text.startswith("❌"):
                status.update(label="✅ 生成完成，正在进行自动质检...", state="running")
                # 自动运行质检
                if auto_check:
                    st.session_state.act_check_result = quality_checker.check_act(full_text)
                status.update(label="✅ 完成", state="complete")
                st.success("✅ 三幕式创意生成完成！")
            else:
                status.update(label="❌ 失败", state="error")
                st.error(full_text)

with col2:
    if st.button("🔍 重新检查创意", use_container_width=True) and st.session_state.generated_acts:
        with st.spinner("正在重新检查创意质量..."):
            st.session_state.act_check_result = quality_checker.check_act(st.session_state.generated_acts)
        st.success("✅ 检查完成！")

# ================== 新增：三幕式创意质检结果展示 ==================
if st.session_state.act_check_result:
    st.divider()
    st.markdown("### 🧐 三幕式创意质检结果")
    with st.expander("查看详细质检报告", expanded=True):
        st.markdown('<div class="check-result-box">', unsafe_allow_html=True)
        st.markdown(st.session_state.act_check_result)
        st.markdown('</div>', unsafe_allow_html=True)

    if "✅ 未发现明显问题" not in st.session_state.act_check_result:
        st.warning("⚠️ 检测到潜在问题，请根据上述建议修改后再进行下一步")

if st.session_state.generated_acts:
    st.divider()
    st.markdown("### 2️⃣ 确认三幕式 & 生成大纲")
    with st.expander("📄 查看生成的三个创意方案", expanded=True):
        st.text_area("AI 建议方案：", value=st.session_state.generated_acts, height=400, disabled=True)
    st.info("请复制您最满意的一个方案（或手动修改）到下方输入框，用于生成 15 集大纲。")

    default_choice = ""
    if "Option 2:" in st.session_state.generated_acts:
        default_choice = st.session_state.generated_acts.split("Option 2:")[-1].split("Option 3:")[0].strip()

    user_choice = st.text_area("确认选用的剧本方案：", value=default_choice, height=150)

    col1, col2 = st.columns([3, 1])
    with col1:
        if st.button("生成 15 集分集大纲 (Step 2)", type="primary", use_container_width=True):
            st.session_state.selected_act = user_choice
            with st.status(f"正在使用 Claude 构思 15 集剧情...", expanded=True) as status:
                prompt = Prompts.OUTLINE_TASK + f"\n[三幕式创意]\n{user_choice}"
                gen = llm_service.generate(Prompts.OUTLINE_SYSTEM, prompt, stream=True)
                stream_container = st.empty()
                full_text = ""
                for chunk in gen:
                    full_text += chunk
                    stream_container.markdown(f'<div class="stream-container" style="height:600px;">{full_text}</div>',
                                              unsafe_allow_html=True)
                st.session_state.outline = full_text
                st.session_state.final_formatted_outline = ""  # 重置格式化结果
                st.session_state.outline_check_result = None  # 重置质检结果

                if not full_text.startswith("❌"):
                    status.update(label="✅ 生成完成，正在进行自动质检...", state="running")
                    # 自动运行质检
                    if auto_check:
                        st.session_state.outline_check_result = quality_checker.check_outline(full_text)
                    status.update(label="✅ 完成", state="complete")
                    st.success("✅ 15 集大纲生成完毕！")
                else:
                    status.update(label="❌ 失败", state="error")
                    st.error(full_text)

    with col2:
        if st.button("🔍 重新检查大纲", use_container_width=True) and st.session_state.outline:
            with st.spinner("正在重新检查大纲质量..."):
                st.session_state.outline_check_result = quality_checker.check_outline(st.session_state.outline)
            st.success("✅ 检查完成！")

    # ================== 新增：大纲质检结果展示 ==================
    if st.session_state.outline_check_result:
        st.divider()
        st.markdown("### 🧐 15集大纲质检结果")
        with st.expander("查看详细质检报告", expanded=True):
            st.markdown('<div class="check-result-box">', unsafe_allow_html=True)
            st.markdown(st.session_state.outline_check_result)
            st.markdown('</div>', unsafe_allow_html=True)

        if "✅ 未发现明显问题" not in st.session_state.outline_check_result:
            st.warning("⚠️ 检测到潜在问题，请根据上述建议修改后再进行下一步")

    # ========================================================================================
    # ================== 终极修复版：使用 st.form 保证状态不丢失 ===========================
    # ========================================================================================
    if st.session_state.outline:
        st.divider()
        st.markdown("### 2.5️⃣ 润色大纲导入与智能格式化")
        st.markdown(
            '<div class="info-box">请将您在其他 AI 处润色好的大纲（或 OCR 识别的文本）粘贴在下方，点击“AI 智能格式化”，系统将自动排版为标准格式。</div>',
            unsafe_allow_html=True)

        # 使用 st.form 包裹，这是唯一能保证按钮点击后状态不丢失的方法
        with st.form(key="format_form", clear_on_submit=False):
            col_left, col_right = st.columns(2)

            with col_left:
                st.subheader("📋 原始文本输入")
                raw_text_input = st.text_area(
                    "粘贴杂乱的大纲文本：",
                    height=350,
                    key="raw_text_input",
                    placeholder="例如：第4集：疯人遗言\n【开头段】\n山谷箭从四面八方射来..."
                )

            with col_right:
                st.subheader("👀 格式化结果")
                # 直接显示 session_state 中永久存储的结果
                if st.session_state.final_formatted_outline:
                    st.text_area(
                        "格式化后的内容（可复制）：",
                        value=st.session_state.final_formatted_outline,
                        height=350,
                        key="formatted_output",
                        disabled=False
                    )
                else:
                    st.info("点击下方按钮开始格式化")

            # 表单提交按钮
            col_submit, col_clear = st.columns([1, 1])
            with col_submit:
                submit_button = st.form_submit_button("✨ AI 智能格式化", type="primary", use_container_width=True)
            with col_clear:
                clear_button = st.form_submit_button("🗑️ 清空结果", use_container_width=True)

        # 处理表单提交
        if submit_button:
            if raw_text_input and len(raw_text_input.strip()) > 10:
                with st.status("正在调用 Claude 进行格式化...", expanded=True) as status:
                    try:
                        # 调用大模型
                        formatted_text = llm_service.generate(
                            Prompts.FORMAT_OUTLINE_SYSTEM,
                            f"请将以下文本严格按照规则格式化：\n\n{raw_text_input}",
                            stream=False
                        )

                        if formatted_text.startswith("❌"):
                            st.error(formatted_text)
                        else:
                            # 永久存储到 session_state
                            st.session_state.final_formatted_outline = formatted_text
                            status.update(label="✅ 格式化完成！", state="complete")
                            st.success("格式化成功！结果已显示在右侧，您可以直接复制或点击下方按钮使用。")
                            # 强制刷新页面以显示结果
                            st.rerun()
                    except Exception as e:
                        st.error(f"❌ 格式化失败: {str(e)}")
                        st.markdown(
                            '<div class="warning-box">💡 调试信息：请检查您的 API Key 是否正确，以及网络连接是否正常。</div>',
                            unsafe_allow_html=True)
            else:
                st.warning("请先在左侧输入文本。")

        if clear_button:
            st.session_state.final_formatted_outline = ""
            st.rerun()

        # ==========================================
        # 🟢 修改点 1：确认使用按钮逻辑优化
        # ==========================================
        st.markdown("---")
        if st.button("✅ 确认使用格式化后的大纲", type="primary", use_container_width=True):
            if st.session_state.final_formatted_outline:
                st.session_state.outline = st.session_state.final_formatted_outline
                st.session_state.scripts = {}  # 清空旧脚本
                st.session_state.script_check_results = {}  # 清空旧脚本质检结果
                st.session_state.outline_check_result = None  # 重置大纲质检结果
                st.success("✅ 大纲已成功更新！即将为您刷新页面...")
                st.rerun()  # 🔴 关键修改：强制刷新，确保下方组件重新渲染
            else:
                st.error("请先执行格式化操作。")

        st.divider()
    # ========================================================================================
    # ================== 功能结束 ===========================================================
    # ========================================================================================

    if st.session_state.outline:
        st.markdown("### 3️⃣ 分镜脚本生成")
        st.info("💡 **提示**：下方是当前即将用于生成分镜的最终大纲，您仍可做最后修改。")
        with st.expander("📄 查看当前最终大纲", expanded=True):
            # ==========================================
            # 🟢 修改点 2：移除固定 key，让内容随 session_state 自动更新
            # ==========================================
            # 移除了 key="final_outline_edit"，因为固定 key 会导致组件值被缓存锁死
            edited_outline = st.text_area(
                "最终确认版大纲：",
                value=st.session_state.outline,
                height=400
            )
            st.session_state.outline = edited_outline

        st.markdown("**请选择生成批次（每次 5 集）：**")
        c1, c2, c3 = st.columns(3)


        def gen_script(label, r):
            with st.status(f"正在使用 Claude 生成 {label} 分镜...", expanded=True) as status:
                p = Prompts.SCRIPT_TASK_TEMPLATE.format(episode_range=r) + f"\n[大纲]\n{st.session_state.outline}"
                gen = llm_service.generate(Prompts.SCRIPT_SYSTEM, p, stream=True)
                stream_container = st.empty()
                full_text = ""
                for chunk in gen:
                    full_text += chunk
                    stream_container.markdown(f'<div class="stream-container" style="height:700px;">{full_text}</div>',
                                              unsafe_allow_html=True)
                st.session_state.scripts[label] = full_text

                if not full_text.startswith("❌"):
                    status.update(label="✅ 生成完成，正在进行自动质检...", state="running")
                    # 自动运行质检
                    if auto_check:
                        st.session_state.script_check_results[label] = quality_checker.check_script(full_text, label)
                    status.update(label=f"✅ {label} 完成", state="complete")
                    st.success(f"✅ {label} 生成成功！")
                else:
                    status.update(label="❌ 失败", state="error")
                    st.error(full_text)


        with c1:
            if st.button("生成 1-5 集"):
                gen_script("1-5集", "1-5")
        with c2:
            if st.button("生成 6-10 集"):
                gen_script("6-10集", "6-10")
        with c3:
            if st.button("生成 11-15 集"):
                gen_script("11-15集", "11-15")

        if st.session_state.scripts:
            st.markdown("#### 📜 脚本预览与下载")
            tabs = st.tabs([f"{k} (含质检)" for k in st.session_state.scripts.keys()])
            for i, (key, content) in enumerate(st.session_state.scripts.items()):
                with tabs[i]:
                    # ================== 新增：分镜脚本质检结果展示 ==================
                    if key in st.session_state.script_check_results:
                        st.markdown("##### 🧐 分镜脚本质检结果")
                        with st.expander("查看详细质检报告", expanded=False):
                            st.markdown('<div class="check-result-box">', unsafe_allow_html=True)
                            st.markdown(st.session_state.script_check_results[key])
                            st.markdown('</div>', unsafe_allow_html=True)

                        col1, col2 = st.columns([3, 1])
                        with col2:
                            if st.button(f"🔍 重新检查 {key}", key=f"recheck_{key}"):
                                with st.spinner("正在重新检查分镜质量..."):
                                    st.session_state.script_check_results[key] = quality_checker.check_script(content,
                                                                                                              key)
                                st.success("✅ 检查完成！")
                                st.rerun()

                        st.divider()

                    try:
                        match = re.search(r"((第\s*\d+\s*集|Episode|镜号).*$)", content, re.DOTALL)
                        if match:
                            csv_text = match.group(1).strip()
                            csv_text = re.sub(r'```\w*\n?', '', csv_text).replace('```', '').strip()
                            import csv

                            data_rows = []
                            reader = csv.reader(csv_text.splitlines())
                            for row in reader:
                                if not row: continue
                                row = [str(x).strip() for x in row]
                                row_str = "".join(row)
                                if (len(row) == 1 or (len(row) < 3 and len(row_str) < 20)) and (
                                        "集" in row_str or "Episode" in row_str):
                                    title = row[0].replace(",", "")
                                    data_rows.append([f"🎬 {title} 🎬", "", "", ""])
                                    continue
                                if "镜号" in row[0]: continue
                                processed_row = []
                                if len(row) >= 3:
                                    if len(row) == 3: row.append("")
                                    rest_text = ",".join(row[2:])
                                    processed_row = row[:4]
                                elif len(row) < 3:
                                    row.extend([""] * (4 - len(row)))
                                    processed_row = row
                                if processed_row and len(processed_row) == 4:
                                    clean_visual = re.sub(r'【.*?】|\[.*?\]', '', processed_row[2]).strip()
                                    processed_row[2] = clean_visual
                                if processed_row and processed_row[0] == "1" and len(data_rows) > 0:
                                    if "🎬" not in data_rows[-1][0]:
                                        data_rows.append(["🎬 下一集 🎬", "", "", ""])
                                if processed_row:
                                    data_rows.append(processed_row)

                            header_list = ["镜号", "场景", "画面内容", "台词 & 音效"]
                            df = pd.DataFrame(data_rows, columns=header_list) if len(data_rows) > 0 else pd.DataFrame(
                                columns=header_list)
                            st.dataframe(df, use_container_width=True, hide_index=True)
                            csv_out = df.to_csv(index=False).encode('utf-8-sig')
                            st.download_button(
                                label=f"📥 下载 {key} CSV",
                                data=csv_out,
                                file_name=f"script_{key}.csv",
                                mime='text/csv'
                            )
                        else:
                            st.warning("⚠️ 未检测到有效内容")
                            st.text(content)
                    except Exception as e:
                        st.error(f"⚠️ 解析异常: {e}")
                        st.text(content)