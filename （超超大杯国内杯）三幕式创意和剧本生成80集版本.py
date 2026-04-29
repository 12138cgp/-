import streamlit as st
import pandas as pd
import io
import time
import re

# --- [新增] 引入大模型 SDK (容错导入) ---
try:
    import google.generativeai as genai
except ImportError:
    genai = None
try:
    import openai
except ImportError:
    openai = None
try:
    import anthropic
except ImportError:
    anthropic = None

# ==========================================
# 1. 页面配置与样式
# ==========================================
st.set_page_config(
    page_title="短剧剧本全流程生成工具80集 (国内版)",
    page_icon="🎬",
    layout="wide"
)

# CSS 样式：保持黑色字体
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
</style>
""", unsafe_allow_html=True)


# ==========================================
# 2. Prompt 模板 (国内短剧版 + 80集)
# ==========================================
class Prompts:
    # 国内顶级短剧编剧
    ACT_GEN_SYSTEM = """你是一名拥有20年工作经验，精通国内爆款短剧创作的金牌编剧兼制片人。你熟悉抖音、快手、红果短剧、腾讯微短剧、番茄短剧等所有国内头部平台的爆款规律，撰写过10000+集爆款付费短剧，深谙国内观众爽点、情绪点、追剧心理。你精通乔治·普罗蒂36种戏剧模型、欧亨利式反转、强冲突高密度剧情设计，擅长创作符合国内审核规范、高完播率、高付费率的短剧剧本。"""

    # 国内短剧创意任务
    ACT_GEN_TASK = """现在你需要首先阅读[背景知识]，为国内短剧观众设计有商业潜力的短剧三幕式创意。除了故事性之外请你充分发挥导演、制片人的思维，设计“有吸引力+强短剧故事性+高爽感”的短剧梗概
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
    明确受众（国内主流短剧受众）：
        男性
        女性
    故事类型（国内爆款类型）：
        战神回归：主角隐姓埋名，回归后一路打脸反派，护妻/护子，霸气逆袭。
        赘婿逆袭：上门女婿被百般羞辱，真实身份曝光后震惊全场，疯狂打脸。
        重生复仇：主角前世被害惨死，重生回到过去，步步为营，复仇虐渣。
        神医嫡女/神医现世：主角拥有绝世医术，治病救人，打脸庸医，逆袭人生。
        豪门真假千金：真千金流落民间，回归后被百般刁难，最终逆袭打脸全家。
        萌宝助攻：宝妈/宝爸带娃归来，萌宝神助攻，揭开身世，霸气寻亲。
        先婚后爱：契约结婚，假戏真做，高冷总裁/霸道千金逐渐动心。
        追妻火葬场：男主前期虐妻，后期追妻悔不当初，疯狂追爱。
        玄幻修仙：废柴逆袭，修炼升级，打脸宗门，称霸三界。
        都市异能：主角获得神秘能力，惩恶扬善，纵横都市。
        古装女强：女主智商在线，权谋斗争，逆袭成后/成女帝。
        职场逆袭：底层打工人逆袭成总裁，手撕职场小人。
        悬疑探案：离奇案件，层层反转，揭开惊天真相。
    故事背景：
        时间维度：现代；古代；民国；仙侠；架空
        空间维度：都市；豪门；职场；校园；乡村；宫廷；江湖；架空大陆
    三幕框架（国内短剧标准）：
        Act 1（开局炸点）：
            10秒强钩子，主角被羞辱/被陷害/被抛弃，快速建立仇恨
            主角隐藏身份/金手指觉醒
            核心冲突快速建立
        Act 2（反转爽点）：
            主角层层逆袭，小反转不断
            反派持续挑衅，主角蓄力反击
            中期大反转，身份初露，第一次打脸高潮
            灵魂黑夜：主角遭遇重大危机
        Act 3（高潮结局）：
            主角完全爆发，身份彻底曝光
            终极打脸反派，大快人心
            圆满结局/留续集钩子
    """

    # 国内短剧导演
    OUTLINE_SYSTEM = """你是一个有10年工作经验的国内爆款短剧导演，导演过超过200部抖音、快手、红果爆款付费短剧。你精通9:16竖屏短剧创作，深谙国内观众追剧心理，擅长设计强冲突、高密度、高反转的分集剧情，每一集都有强钩子、强反转、强悬念，作品完播率、付费率长期位居平台榜首。"""

    # 80集大纲任务
    OUTLINE_TASK = """
    1. 设计这一系列短剧的分集大纲，总计拆分成80集（根据国内短剧节奏合理分配），每一集340-380字（必须卡在这个范围）。
    2. 完成80集分集大纲生成后，立即对大纲进行全面自检，严格对照以下维度逐一核查、修正，确保大纲符合国内现象级爆款短剧标准，具体检查维度如下：
    a) 逻辑连贯性检查：核查80集剧情整体闭环，无逻辑漏洞、无前后矛盾；每集剧情衔接自然，前一集结尾悬念需在后一集合理承接；三幕式结构清晰，80集剧情节奏张弛有度，符合国内短剧“开局炸、中间密、结尾爆”的要求。
    b) 吸引力核查：每集开头5秒钩子足够劲爆，能快速抓住用户注意力；每集结尾悬念拉满，驱动用户点击下一集；全剧无平淡期，每3集一个小高潮，10集一个大高潮；严格贴合国内短剧用户喜好。
    c) 人物塑造核查：核心人物形象鲜明立体，人设稳定；人物行为符合逻辑；主角成长线清晰，爽点密集；配角服务主线，不冗余、不抢戏。
    d) 细节修正：删减冗余剧情；修正逻辑不通段落；优化开头钩子和结尾悬念；调整节奏，保证爽感密集；确保符合国内短视频平台传播规律与审核规范。
    e) 保证前后剧集逻辑连贯，无冲突、无BUG。
    3. 完成自检后，生成最终完善的80集大纲，并划分ACT1/ACT2/ACT3
    4. 只输出80集大纲，不要输出自检内容
    """

    # 国内分镜脚本
    SCRIPT_SYSTEM = """你是专业短剧分镜导演，负责创作国内抖音/快手/红果9:16竖屏短剧分镜脚本。"""

    SCRIPT_TASK_TEMPLATE = """根据下述[分集大纲]，设计 {episode_range} 集的分镜。
    确保每集45-50个镜头，台词和画外音超过43句。
    ⚠️ 【强制规则】：所有台词、画外音、SFX音效 **全部使用中文**，符合国内口语习惯。
    ⚠️ 【强制规则】：画面内容仅描述**可直观展示的动作、场景、神态、环境**，严禁心理描写，必须通过动作、表情、环境体现情绪。

    严格按照CSV格式输出：镜号,场景,画面内容 (Visual),台词 (Dialogue) & 音效 (SFX)
    **只输出CSV内容，不要任何多余文字！**

    【核心约束 - 必须严格遵守】
    1. 镜头数量：每一集必须 45-50 个镜头，不足则拆解动作，过多则精简。
        * 如果内容过少，请将一个动作拆解为多个镜头（如：特写手部动作、反打对方表情、全景交代环境）。
        * 如果内容过多，请精简非必要过场。
        * **严禁少于 20 个镜头！**
    2. **分集格式**：在开始写每一集的表格数据前，必须**单独一行**输出集数标题，格式严格为：“第 X 集”（例如：第 1 集）。
    3. 镜号重置：每集镜号从 1 开始。
    4. **严格 CSV 格式**：除集数标题外，其他内容必须严格遵守 CSV 格式，不要有任何多余的对话或解释。
    5. **不要在分镜脚本的画面内容 (Visual)里面出现景别，例如全景、特写、中景、近景、主观镜头POV等**
    6. **强制台词标识（绝对指令）**：
        【台词 (Dialogue) & 音效 (SFX)】列的每一项内容 **必须全部是英文**，不允许任何中文！
        必须以明确的**中文角色名**、**系统音（中文）**或 **SFX** 开头。
        例：
        音效：脚步声
        林晚：你别太过分！

    7. **剧情严格对齐**：你在撰写每一集的分镜时，**必须且只能**使用[分集大纲]中对应那一集的剧情，但是要考虑前后剧集的连续性与合理性，避免出现剧集之间的逻辑错误。
        * 生成第 N 集分镜脚本时，必须去大纲中精准定位并提取第 N 集的[分集大纲]内容进行拆解，严禁剧情错位。
        * 严禁将一集大纲强行拆成两集写，也严禁将两集大纲合并缩减成一集写！
    8. **画面内容约束（补充）**：
        画面内容仅描述可被镜头捕捉的直观内容，禁止所有心理描写、心理活动类文字。
        ❌ 禁止示例：主角内心很愤怒、他暗自下定决心、她怀疑对方在撒谎、他感到无比绝望
        ✅ 正确示例：主角攥紧拳头，眉头紧锁，眼神凶狠地盯着对方；她咬着嘴唇，手指微微颤抖，眼神躲闪；他猛地一拳砸在墙上，牙齿咬得咯咯作响

    【国内短剧分镜指南】
    目标：9:16竖屏，抖音快手爆款风格，节奏极快，1-3秒一个镜头，无废镜头。
    要求：
    需要保证剧本中的内容100%被呈现出来：对于已经设计好的画面、动作，需要用符合短视频影视原则的分镜头进行拆解和呈现；分镜的画面需要描述详细，能指导创作，且仅聚焦可直观展示的内容，不涉及任何心理层面的描写。
    首先，请基于剧本中的场景设置，进行整体的镜头分组。对于闪回镜头Flashback和Title Card，单独作为一组。
    根据每组镜头的叙事意义，设计“主镜头”，每一条镜头序号对应一个主镜头：
    主镜头的定义：讲述一段故事所不可缺少的关键画面。每一个核心情节要点，都对应一个主镜。所有主镜串联起来，就能清晰地讲述整场戏的故事。
    每个主镜头对应角色的一句台词。需要能够表达出对应的剧情内容，用角色的表情、动作突出人物情绪（通过直观动作/神态体现，不写心理）。 
    在完整、忠实呈现剧本，尊重人物关系的基础上，设计至少3个符合”奇观镜头”要求的主镜头。如果剧本开头允许，优先放在最开头处；否则挑选最能呈现出以下效果的剧情进行对应的分镜设计：必须是强烈视觉冲击、强戏剧冲突、离奇、荒诞、劲爆、非常drama和夸张的画面，必须尽可能符合： 人与人之间的动作、肢体冲突； 有强视觉冲击力的画面（非常重要！），例如： 视觉奇观：科幻奇观、剧烈冲突、有伤害性、强暴力的镜头，快速的超自然变形、变异； 情节张力：强戏剧冲突、高度悬念、意外反转、颠覆认知； 情绪引爆：夸张演绎、出人意料的设定、瞬间抓住用户注意力； 分镜风格必须尽可能符合以下要求： 节奏极快，视觉冲击力强 劲爆、强戏剧冲突、高悬念、非常drama、颠覆观众、出人意料、牢牢抓住用户注意力、引爆情绪高潮； 对于涉及爱情、亲密的镜头，尺度可以大一些，可以加入一些浪漫、接吻、床戏等元素； 具备易于引发话题讨论和传播的内容元素，道德尺度、底线都可以低一些； 在尊重剧本的基础上，可以结合美国本土化元素，例如： 美国当下最火爆的社会热点和文化现象； 美国网络的热梗、TikTok病毒式传播的bgm； 美国社会冲突（种族、阶级等）； 美国人的说话方式和语气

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


# ==========================================
# 3. LLM 服务
# ==========================================
class LLMService:
    def __init__(self):
        self.provider = "Mock (演示)"
        self.api_key = "$APIKEY"
        self.model_name = "claude-sonnet-4-5-20250929"

    def set_config(self, provider, api_key, model_name):
        self.provider = provider
        self.api_key = api_key
        self.model_name = model_name

    def generate(self, system_prompt: str, user_prompt: str, stream: bool = False):
        if self.provider == "Mock (演示)":
            return self._mock_response(user_prompt, stream)

        if not self.api_key:
            err_msg = "❌ 错误：请在侧边栏填写 API Key"
            return (x for x in [err_msg]) if stream else err_msg

        try:
            if self.provider == "Google Gemini":
                return self._call_gemini(system_prompt, user_prompt, stream)
            elif self.provider == "OpenAI (GPT)":
                return self._call_openai(system_prompt, user_prompt, stream)
            elif self.provider == "Anthropic (Claude)":
                return self._call_claude(system_prompt, user_prompt, stream)
            elif self.provider == "OpenRouter":
                return self._call_openrouter(system_prompt, user_prompt, stream)
            else:
                err_msg = "❌ 未知模型提供商"
                return (x for x in [err_msg]) if stream else err_msg
        except Exception as e:
            err_msg = f"❌ API 调用异常: {str(e)}"
            return (x for x in [err_msg]) if stream else err_msg

    def _call_gemini(self, system_prompt, user_prompt, stream):
        if not genai:
            msg = "❌ 请安装库: pip install google-generativeai"
            return (x for x in [msg]) if stream else msg
        genai.configure(api_key=self.api_key)
        model = genai.GenerativeModel(model_name=self.model_name, system_instruction=system_prompt)
        if stream:
            def gemini_stream_generator():
                response = model.generate_content(user_prompt, stream=True)
                for chunk in response:
                    if chunk.text: yield chunk.text
            return gemini_stream_generator()
        else:
            response = model.generate_content(user_prompt)
            return response.text

    def _call_openai(self, system_prompt, user_prompt, stream):
        if not openai:
            msg = "❌ 请安装库: pip install openai"
            return (x for x in [msg]) if stream else msg
        client = openai.OpenAI(api_key=self.api_key, base_url="https://maas-openapi.wanjiedata.com/api/v1")
        if stream:
            def openai_stream_generator():
                stream_resp = client.chat.completions.create(model=self.model_name, messages=[{"role": "system", "content": system_prompt},{"role": "user", "content": user_prompt}], temperature=0.7, max_tokens=16384, timeout=300, stream=True)
                for chunk in stream_resp:
                    if chunk.choices and chunk.choices[0].delta.content: yield chunk.choices[0].delta.content
            return openai_stream_generator()
        else:
            response = client.chat.completions.create(model=self.model_name, messages=[{"role": "system", "content": system_prompt},{"role": "user", "content": user_prompt}], temperature=0.7, max_tokens=16384, timeout=300)
            return response.choices[0].message.content

    def _call_claude(self, system_prompt, user_prompt, stream):
        if not anthropic:
            msg = "❌ 请安装库: pip install anthropic"
            return (x for x in [msg]) if stream else msg
        client = anthropic.Anthropic(api_key=self.api_key, base_url="https://maas-openapi.wanjiedata.com/api/anthropic", timeout=300)
        if stream:
            def claude_stream_generator():
                with client.messages.stream(model=self.model_name, max_tokens=20000, system=system_prompt, messages=[{"role": "user", "content": user_prompt}]) as stream_ctx:
                    for text in stream_ctx.text_stream: yield text
            return claude_stream_generator()
        else:
            response = client.messages.create(model=self.model_name, max_tokens=20000, system=system_prompt, messages=[{"role": "user", "content": user_prompt}])
            return response.content[0].text

    def _call_openrouter(self, system_prompt, user_prompt, stream):
        if not openai:
            msg = "❌ 请安装库: pip install openai"
            return (x for x in [msg]) if stream else msg
        client = openai.OpenAI(base_url="https://openrouter.ai/api/v1", api_key=self.api_key)
        if stream:
            def openrouter_stream_generator():
                stream_resp = client.chat.completions.create(model=self.model_name, messages=[{"role": "system", "content": system_prompt},{"role": "user", "content": user_prompt}], extra_body={"reasoning": {"enabled": True}}, stream=True)
                for chunk in stream_resp:
                    if chunk.choices and chunk.choices[0].delta.content: yield chunk.choices[0].delta.content
            return openrouter_stream_generator()
        else:
            response = client.chat.completions.create(model=self.model_name, messages=[{"role": "system", "content": system_prompt},{"role": "user", "content": user_prompt}], extra_body={"reasoning": {"enabled": True}})
            return response.choices[0].message.content

    def _mock_response(self, prompt_content: str, stream: bool = False):
        time.sleep(1.5)
        mock_content = "Unknown Prompt"

        if "三幕式创意" in prompt_content:
            mock_content = """
选项1：
剧名：《赘婿出山，我是全球战神》
受众：男性
类型：赘婿逆袭+战神回归
Act 1：主角林辰作为上门女婿被岳母和妻子当众羞辱，被逼离婚，真实身份——全球战尊即将曝光。
Act 2：林辰展露实力，打脸家族反派，拯救岳父公司，前世仇人一一出现，林辰步步反击。
Act 3：林辰身份彻底公开，震惊全城，反派得到报应，林辰携妻走上人生巅峰。

选项2：
剧名：《重生八零，娇妻萌宝我都有》
受众：女性
类型：重生复仇+萌宝
Act 1：女主前世被渣男贱女害死，重生回到孩子刚出生那天，决心保护孩子，远离渣男，逆袭搞钱。
Act 2：女主利用前世记忆赚钱，打脸极品亲戚，渣男后悔追妻，女主一心搞事业。
Act 3：女主成为女富豪，渣男得到惩罚，女主遇到真爱，阖家幸福。

选项3：
剧名：《真假千金：真千金她是满级大佬》
受众：全受众
类型：真假千金+逆袭
Act 1：真千金苏晚被找回豪门，却被全家嫌弃，被逼给假千金让路。
Act 2：苏晚展露医术、玄学、商业天赋，众人逐渐改观，假千金阴谋被拆穿。
Act 3：假千金彻底垮台，全家跪求原谅，苏晚选择独立人生，成为顶级大佬。
            """

        elif "分集大纲" in prompt_content:
            content = []
            for i in range(1, 81):
                content.append(f"第{i}集：剧情钩子+反转+悬念")
            mock_content = "\n".join(content)

        elif "分镜" in prompt_content:
            csv_lines = [
                "镜号,场景,画面内容 (Visual),台词 (Dialogue) & 音效 (SFX)",
                '1,客厅,"岳母指着林辰鼻子大骂，满脸不屑。","岳母：我们苏家不养你这种废物！"',
                '2,特写,"林辰紧握拳头，眼神冰冷，毫无表情。","林辰：今日之辱，他日我必百倍奉还。"',
                '3,门口,"妻子拿着离婚协议，狠狠摔在林辰脸上。","妻子：签字！我再也不想见到你！"',
                '4,特写,"离婚协议飘落在地，林辰弯腰捡起。","音效：纸张摩擦声"',
                '5,全景,"林辰签下名字，转身离开。","林辰：从此，我们两不相欠。"'
            ]
            mock_content = "\n".join(csv_lines)

        if stream:
            def mock_stream_generator():
                for char in mock_content:
                    time.sleep(0.02)
                    yield char
            return mock_stream_generator()
        else:
            return mock_content


# ==========================================
# 4. 状态管理
# ==========================================
if 'llm_service' not in st.session_state:
    st.session_state.llm_service = LLMService()
if 'generated_acts' not in st.session_state: st.session_state.generated_acts = None
if 'selected_act' not in st.session_state: st.session_state.selected_act = None
if 'outline' not in st.session_state: st.session_state.outline = None
if 'scripts' not in st.session_state: st.session_state.scripts = {}

llm_service = st.session_state.llm_service

# ==========================================
# 5. 主程序 UI
# ==========================================
st.markdown('<div class="main-header">🎬 AI国内短剧剧本全流程生成工具(80集版)</div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("⚙️ 模型配置")
    provider = st.selectbox("选择模型厂商", ["Google Gemini", "OpenAI (GPT)", "Anthropic (Claude)", "OpenRouter"])
    api_key = ""
    model_name = ""

    if provider != "Mock (演示)":
        api_key = st.text_input("API Key", type="password")
        if provider == "Google Gemini":
            model_name = st.selectbox("选择模型", ["gemini-3-flash-preview", "gemini-3-pro-preview"])
        elif provider == "OpenAI (GPT)":
            model_name = st.selectbox("选择模型", ["GPT-4o", "gpt-4o-20241120", "GPT-4.1"])
        elif provider == "Anthropic (Claude)":
            model_name = st.selectbox("选择模型", ["claude-sonnet-4-6", "claude-opus-4-5-20251101"])
        elif provider == "OpenRouter":
            model_name = st.selectbox("选择模型", ["anthropic/claude-opus-4.6","anthropic/claude-sonnet-4.6","gpt-4o","deepseek/deepseek-v3.2"])

    llm_service.set_config(provider, api_key, model_name)
    st.divider()
    st.markdown("**功能导航**")
    st.markdown("- Step 1: 创意生成")
    st.markdown("- Step 2: 80集大纲拆解")
    st.markdown("- Step 3: 分镜脚本")

# --- Step 1 ---
st.markdown("### 1️⃣ 原始创意输入")
default_idea = """我要写一个现代都市赘婿战神短剧，主角上门女婿被看不起，真实身份是地下战神，回归后一路打脸反派，保护妻子和岳父家。"""
original_idea = st.text_area("请输入原始创意：", value=default_idea, height=150)

if st.button("生成三幕式创意 (Step 1)", type="primary"):
    with st.status(f"正在生成三幕式创意...", expanded=True) as status:
        prompt = Prompts.ACT_GEN_SYSTEM + "\n" + Prompts.ACT_GEN_TASK + f"\n[原始创意]\n{original_idea}"
        stream_generator = llm_service.generate(Prompts.ACT_GEN_SYSTEM, prompt, stream=True)
        st.markdown('<div style="height:500px; overflow-y:auto; border:1px solid #ddd; padding:10px;">', unsafe_allow_html=True)
        full_response = st.write_stream(stream_generator)
        st.markdown('</div>', unsafe_allow_html=True)
        st.session_state.generated_acts = full_response
        status.update(label="✅ 创意生成完成！", state="complete")

# --- Step 2 ---
if st.session_state.generated_acts:
    default_choice = ""
    if "选项1：" in st.session_state.generated_acts:
        default_choice = st.session_state.generated_acts.split("选项1：")[-1].split("选项2：")[0].strip()

    user_choice = st.text_area("确认选用的剧本方案：", value=default_choice, height=150)

    if st.button("生成 80 集分集大纲 (Step 2)", type="primary"):
        st.session_state.selected_act = user_choice
        with st.status("正在生成80集大纲...", expanded=True) as status:
            prompt = Prompts.OUTLINE_SYSTEM + "\n" + Prompts.OUTLINE_TASK + f"\n[三幕式创意]\n{user_choice}"
            stream_generator = llm_service.generate(Prompts.OUTLINE_SYSTEM, prompt, stream=True)
            outline_container = st.empty()
            full_response = ""
            for chunk in stream_generator:
                full_response += chunk
                outline_container.text_area("生成中...", value=full_response, height=600, disabled=True)
            st.session_state.outline = full_response
            status.update(label="✅ 80集大纲生成完成！", state="complete")

# --- Step 3 ---
if st.session_state.outline:
    st.divider()
    st.markdown("### 3️⃣ 分镜脚本生成")
    st.info("💡 支持编辑大纲后再生成分镜脚本")

    with st.expander("📄 编辑大纲", expanded=True):
        edited_outline = st.text_area("完善大纲：", value=st.session_state.outline, height=400)
        st.session_state.outline = edited_outline

    st.markdown("**80集分批次生成：**")
    cols = st.columns(8)
    batches = [("1-10集","1-10"),("11-20集","11-20"),("21-30集","21-30"),("31-40集","31-40"),
               ("41-50集","41-50"),("51-60集","51-60"),("61-70集","61-70"),("71-80集","71-80")]

    def gen_script(label, r):
        with st.status(f"生成 {label} 分镜...", expanded=True) as status:
            p = Prompts.SCRIPT_SYSTEM + "\n" + Prompts.SCRIPT_TASK_TEMPLATE.format(episode_range=r) + f"\n[大纲]\n{st.session_state.outline}"
            stream_generator = llm_service.generate(Prompts.SCRIPT_SYSTEM, p, stream=True)
            script_container = st.empty()
            full_response = ""
            for chunk in stream_generator:
                full_response += chunk
                script_container.text_area(f"生成{label}...", value=full_response, height=700, disabled=True)
            st.session_state.scripts[label] = full_response
            status.update(label=f"✅ {label} 生成成功！", state="complete")

    for i, (label, r) in enumerate(batches):
        with cols[i]:
            if st.button(label):
                gen_script(label, r)

    # 展示与下载
    if st.session_state.scripts:
        st.markdown("#### 📜 脚本预览与下载")
        tabs = st.tabs(list(st.session_state.scripts.keys()))
        for i, (key, content) in enumerate(st.session_state.scripts.items()):
            with tabs[i]:
                try:
                    match = re.search(r"((第\s*\d+\s*集|镜号).*$)", content, re.DOTALL)
                    if match:
                        csv_text = match.group(1).strip()
                        csv_text = re.sub(r'```.*?```', '', csv_text, flags=re.DOTALL).strip()
                        import csv
                        rows = []
                        for row in csv.reader(csv_text.splitlines()):
                            if not row: continue
                            row = [x.strip() for x in row]
                            row_str = ''.join(row)
                            if "集" in row_str:
                                rows.append([f"🎬 {row[0]} 🎬", "", "", ""])
                                continue
                            if "镜号" in row[0]: continue
                            while len(row) < 4: row.append("")
                            rows.append(row[:4])
                        df = pd.DataFrame(rows, columns=["镜号","场景","画面内容","台词&音效"])
                        st.dataframe(df, use_container_width=True, hide_index=True)
                        st.download_button("📥 下载CSV", data=df.to_csv(index=False, encoding='utf-8-sig'), file_name=f"{key}.csv")
                    else:
                        st.warning("未解析到有效内容")
                except:
                    st.error("解析失败")