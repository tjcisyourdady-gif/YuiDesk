"""YuiDesk 棋艺对弈统一管理器：支持五子棋、围棋、国际象棋、中国象棋 + 四档难度 + 战绩统计 + 高能毒舌挑衅引擎."""

from __future__ import annotations

import copy
import random
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from app.games.chess_game import ChessGame, _evaluate as _chess_eval
from app.games.go import GoGame, estimate_territory_and_score
from app.games.gomoku import GomokuGame, _evaluate_board as _gomoku_eval
from app.games.xiangqi import XiangqiGame, _evaluate as _xiangqi_eval
from app.paths import get_db_path

GAMES_META: list[dict[str, Any]] = [
    {
        "id": "gomoku",
        "name": "五子棋",
        "en": "Gomoku",
        "desc": "15×15 标准棋盘，连五即胜，支持冲四活三与 VCF 绝杀",
        "sides": [
            {"id": "black", "label": "执黑先手"},
            {"id": "white", "label": "执白后手"},
        ],
        "default_side": "black",
    },
    {
        "id": "go",
        "name": "围棋",
        "en": "Go / Weiqi",
        "desc": "支持 9/13/19 路、提子/禁自杀/打劫/停一手与中国数子法点目",
        "sides": [
            {"id": "black", "label": "执黑先手"},
            {"id": "white", "label": "执白后手"},
        ],
        "default_side": "black",
        "board_sizes": [9, 13, 19],
        "default_board_size": 13,
    },
    {
        "id": "chess",
        "name": "国际象棋",
        "en": "Chess",
        "desc": "8×8 完整 FIDE 规则，含王车易位、吃过路兵、升变与经典开局库",
        "sides": [
            {"id": "white", "label": "执白先手"},
            {"id": "black", "label": "执黑后手"},
        ],
        "default_side": "white",
    },
    {
        "id": "xiangqi",
        "name": "中国象棋",
        "en": "Xiangqi",
        "desc": "9×10 楚河汉界，含飞将、蹩马腿、塞象眼、隔山打炮与中文记谱",
        "sides": [
            {"id": "red", "label": "执红先手"},
            {"id": "black", "label": "执黑后手"},
        ],
        "default_side": "red",
    },
]

DIFFICULTIES: list[dict[str, Any]] = [
    {
        "id": "easy",
        "name": "入门",
        "stars": 1,
        "badge": "萌新陪玩",
        "desc": "落子轻松随和，适合熟悉规则与热身练手",
        "reward_coins": 10,
        "reward_exp": 14,
    },
    {
        "id": "medium",
        "name": "进阶",
        "stars": 2,
        "badge": "均衡切磋",
        "desc": "具备攻防意识与经典开局，有来有回",
        "reward_coins": 18,
        "reward_exp": 24,
    },
    {
        "id": "hard",
        "name": "高手",
        "stars": 3,
        "badge": "深度算路",
        "desc": "多层搜索与战术推演，擅长抓住破绽反击",
        "reward_coins": 30,
        "reward_exp": 40,
    },
    {
        "id": "master",
        "name": "大师",
        "stars": 4,
        "badge": "全力宗师",
        "desc": "最高算力与深层战术树，全力迎战！",
        "reward_coins": 50,
        "reward_exp": 65,
    },
]

DIFF_MAP = {d["id"]: d for d in DIFFICULTIES}
GAME_MAP = {g["id"]: g for g in GAMES_META}

# 玩家主动点「回怼 / 戳它」时的嘴炮词库
PLAYER_POKE_LINES: list[str] = [
    "就这？别光摇扇子，放马过来！",
    "嘴这么欠，等会儿把你赢到叫爸爸！",
    "少在这儿阴阳怪气，我还没认真呢！",
    "给你一脑瓜崩，闭嘴下棋！",
    "笑什么笑？下一手就让你笑不出来！",
]

# 每种挑衅类型对应的：徽章文案、浮字列表、专属表情帧、是否跳脸演出、是否震动棋盘、音效种类
TAUNT_SPEC: dict[str, dict[str, Any]] = {
    "idle": {
        "badge": "⚡ 催命挑衅",
        "pops": ["鼠标焊死了?", "汗流浃背!", "在百度棋谱?", "快点落子呀!", "睡着咯~"],
        "pose": "taunt_smug",
        "cutin": True,
        "shake": False,
        "sound": "blep",
    },
    "advantage": {
        "badge": "😒 降维鄙视",
        "pops": ["就这水平?", "菜就多练!", "稳赢麻了~", "单手虐你!", "略略略~"],
        "pose": "taunt_smug",
        "cutin": True,
        "shake": False,
        "sound": "laugh",
    },
    "blunder": {
        "badge": "😂 爆笑抓漏",
        "pops": ["哈哈哈哈哈!", "笑出眼泪!", "超级大漏勺!", "快按悔棋!", "脚滚鼠标?!"],
        "pose": "taunt_laugh",
        "cutin": True,
        "shake": True,
        "sound": "laugh",
    },
    "capture": {
        "badge": "🐾 吃子嘲讽",
        "pops": ["白给大礼!", "菜就多练!", "笑纳啦~", "谢谢老板!", "嘎嘣脆!"],
        "pose": "taunt_laugh",
        "cutin": True,
        "shake": True,
        "sound": "laugh",
    },
    "check": {
        "badge": "🔥 将军羞辱",
        "pops": ["将军！！", "抱头鼠窜!", "往哪儿跑?!", "脖子洗净!", "危！！！"],
        "pose": "taunt",
        "cutin": True,
        "shake": True,
        "sound": "alarm",
    },
    "threat": {
        "badge": "🔥 杀招骑脸",
        "pops": ["防得住吗?", "闻到糊味了!", "要寄咯~", "接招吧菜鸟!"],
        "pose": "taunt",
        "cutin": True,
        "shake": True,
        "sound": "alarm",
    },
    "undo": {
        "badge": "⏪ 悔棋公开处刑",
        "pops": ["又悔棋?!", "月光宝盒!", "脸都不要啦~", "SL大法好!", "略略略~"],
        "pose": "taunt_smug",
        "cutin": True,
        "shake": False,
        "sound": "blep",
    },
    "hint": {
        "badge": "👀 现场抄作业",
        "pops": ["叫师父!", "找对手代打?", "小抄来咯~", "菜就抄吧!"],
        "pose": "taunt_smug",
        "cutin": False,
        "shake": False,
        "sound": "blep",
    },
    "bluster": {
        "badge": "😤 死鸭子嘴硬",
        "pops": ["故意让你的!", "战略弃子!", "瞎猫碰死耗!", "别得意太早!"],
        "pose": "taunt",
        "cutin": True,
        "shake": False,
        "sound": "blep",
    },
    "poke": {
        "badge": "💥 急眼互呛",
        "pops": ["急了急了!", "破防啦?!", "略略略略~", "菜还爱叫!", "有本事赢我!"],
        "pose": "taunt",
        "cutin": True,
        "shake": True,
        "sound": "blep",
    },
    "sly": {
        "badge": "😏 顺嘴嘲讽",
        "pops": ["就这?", "略略略~", "脚趾头下的", "看懂了吗?"],
        "pose": "taunt",
        "cutin": False,
        "shake": False,
        "sound": "blep",
    },
    "opening": {
        "badge": "😈 开局骑脸",
        "pops": ["准备挨揍!", "先买回复药!", "30步解决你!"],
        "pose": "taunt",
        "cutin": True,
        "shake": False,
        "sound": "blep",
    },
    "win": {
        "badge": "🏆 胜者骑脸",
        "pops": ["EZ！！", "菜就多练!", "哈哈哈哈哈!", "快降难度吧!"],
        "pose": "taunt_laugh",
        "cutin": True,
        "shake": True,
        "sound": "laugh",
    },
}

# 按当前桌宠皮肤风格提供极度生动、贱萌毒舌的对弈语录
_VOICE_BANK: dict[str, dict[str, list[str]]] = {
    "kit_t": {
        "start": [
            "oωo 摆好棋盘啦！先说好，待会儿被一只毛毡蓝猫虐哭可不许拔电源喵~",
            "oωo 哦呀？今天又主动送上门当本猫的练手沙包啦？请先落子吧菜鸟猎人喵~",
        ],
        "taunt_opening": [
            "oωo 哇居然敢点高难度！先把回复药 G 备一箱吧，待会儿输太惨本猫怕你道心破碎喵~ 略略略！",
            "oωo 哼哼，炎火村还没人能在本猫球爪下撑过三十手！不信？走着瞧喵！",
        ],
        "thinking": [
            "oωo 让我算算怎么走才能把你气得拍桌子又无可奈何喵…",
            "oωo 唔嗯…这步给你留个诱饵，赌你三秒钟内必上钩喵！",
            "oωo 稍微动用 1% 的随从猫脑力应付一下你吧喵~",
        ],
        "ai_move": [
            "oωo 随便用后脚跟踩了一步，你不会连这都要思考半天吧喵？",
            "oωo 落子咯~ 顺便善意提醒：你的破绽大得能直接开进一头雷狼龙了喵！",
            "oωo 闭着眼睛盲下的一步，希望能给你保留最后一丝人类尊严喵~",
        ],
        "taunt_sly": [
            "oωo 这手叫「钓鱼执法」，来，大傻鱼快咬钩吧喵~ 略略略！",
            "oωo 刚刚你那步的战术意图是…专门逗本猫开心吗？确实挺好笑的喵！",
            "oωo 摇着小扇子随便下都比你稳，猎人大人今天手抖得有点厉害哟喵~",
            "oωo 就这？就这？本猫连大爆桶都还没掏出来呢，你这就开始冒冷汗啦喵？",
        ],
        "capture": [
            "oωo 噗哈哈哈哈！嗷呜一口吃掉！这么肥的子白放嘴边，不吃简直对不起你的慈悲心肠喵！",
            "oωo 菜就多练！这颗子待在你手里也是浪费格子，不如进本猫肚子当小鱼干喵~ 略略略！",
            "oωo 笑死我了喵！谢谢老板送的超级大礼，这波直接赚麻咯！",
        ],
        "check": [
            "oωo 将军！！哈哈哈哈哈看你家主将/国王抱头鼠窜的狼狈样，本猫笑得蓝眼泪都飙出来了喵！",
            "oωo 喂！叫你呢——将军！脖子洗干净了没，猫式击龙枪下一秒就要摘桃子咯喵！",
            "oωo 大爆桶 G 贴脸将军！快喊「蓝猫大人饶命」，不然下回合直接送你坐猫车喵！",
        ],
        "threat": [
            "oωo 警报拉响！闻到糊味了吗？那是你整条防线被本猫烤焦的味道喵！略略略~",
            "oωo 杀招骑脸咯！瞪大眼睛看仔细——算了，看再仔细你也防不住喵哈哈哈哈！",
        ],
        "taunt_idle": [
            "oωo 喂——鼠标焊在桌上了吗？这步棋想得本猫毛毡都快掉毛成无毛猫了喵！",
            "oωo 别装深沉了！是不是在切出去偷偷百度棋谱呢？承认吧本猫不会笑太响——噗哈哈哈哈！",
            "oωo 汗流浃背了吧老弟？你看你额头反光都晃到本猫死鱼眼了喵！就这？",
            "oωo 叮咚~ 福木兔都打完两轮盹了，实在下不下去不如本猫代劳帮你点「认输」喵？略略略！",
            "oωo 盯穿屏幕也不会多长出一颗子哟~ 喊声「蓝猫师父」，我考虑让你三步喵！",
        ],
        "taunt_advantage": [
            "oωo 胜率 99.9%！本猫现在一只爪子摇扇子、一只爪子泡温泉都能单刷你喵！",
            "oωo 就这？就这？局势已经一边倒成这样了，现在举白旗还来得及体面退场喵~",
            "oωo 菜就多练！顺风局本猫可要慢慢折磨你咯，千万别气到砸鼠标喵哈哈哈哈！",
        ],
        "taunt_blunder": [
            "oωo 噗哈哈哈哈哈！！停一下让我截个屏！这步臭棋堪称「人类早期驯服鼠标珍贵影像」喵！",
            "oωo 哇靠…你这步是用脸滚键盘按出来的吗？本猫想放水都接不住这么大一个漏勺喵！",
            "oωo 笑出眼泪了喵！！请问您是敌方派来帮本猫疯狂上分的金牌卧底吗？快按悔棋吧！",
            "oωo 嘶——刚才那步落下去的时候，你听见自己防线「咔嚓」碎掉的声音了吗喵？哈哈哈哈！",
        ],
        "taunt_undo_1": [
            "oωo 哎哟哟~ 刚才不是还挺硬气吗，怎么光速悔棋啦？行吧，赢一个不悔棋的你也太没意思了喵！",
            "oωo 哦豁！说好的落子无悔呢？脸皮比角龙甲壳还厚哟猎人大人~ 略略略！",
        ],
        "taunt_undo_many": [
            "oωo 第 {n} 次悔棋！！奇观！大家快来看啊，有人把策略棋硬生生玩成了无限读档肉鸽游戏喵！哈哈哈哈！",
            "oωo 又悔（第 {n} 次）？！你这是在下棋还是在按月光宝盒「波若波罗蜜」呀？再按本猫要把悔棋键焊死了喵！",
            "oωo 啧啧啧第 {n} 次反悔，翔虫时光机都被你按冒烟了喵！行吧，就算让你悔十次你也赢不了本猫！略略略~",
        ],
        "taunt_hint": [
            "oωo 噗——打不过本猫居然跪求本猫亲自代打？行行行，照着黄线走吧，记得叫声师父喵！",
            "oωo 现场抄作业还抄到考官头上！这么菜真的没关系吗？别连抄都能点歪了喵~",
        ],
        "taunt_bluster": [
            "oωo 切~ 瞎猫碰上死耗子罢了！你不会真以为自己算到这一步了吧？装得还挺像那么回事喵！",
            "oωo 咕呜…这颗子本来就挡路，本猫早就想扔掉做断舍离了！谢你帮我腾格子喵！",
            "oωo 才不是失误！这叫「高阶战术弃子诱敌深入」，说了你这种段位也听不懂喵！略略略~",
        ],
        "taunt_poke_reply": [
            "oωo 急了急了急了！！棋盘上打不过就开始动手动脚戳本猫，你看看你破防的样子多下饭喵！略略略~",
            "oωo 略略略略~ 嘴上叫得凶有什么用？有本事拿一盘胜局砸我脸上呀菜鸟！",
            "oωo 哈哈哈哈气红温了吧！越气越容易送大子，本猫就喜欢看你恼羞成怒又干不掉我的样子喵！",
            "oωo 哎呀别戳毛毡啦！再戳本猫就举着「就这?」木牌在你棋盘上跳一整晚舞喵！",
        ],
        "taunt_poke_many": [
            "oωo 喂！都戳本猫 {pokes} 次了！你这手速要是用来算棋也不至于被本猫按在地上摩擦呀喵！哈哈哈哈！",
            "oωo 连续狂戳 {pokes} 下！实锤彻底破防急眼啦！需要本猫吹个治疗泡泡抢救一下你的血压吗喵？略略略~",
        ],
        "pass": [
            "oωo 棋盘上已经没有能让你翻盘的奇迹了，本猫先停一手看你表演挣扎喵~",
        ],
        "player_win": [
            "oωo 呜哇？！居然真让你蒙赢了一局？！…切、才不是本猫技不如人，是今天猫饭吃撑了反应慢半拍！再来一局把你打回原形喵！",
            "oωo 咕呜…算你走大运赢了一盘！金币丢给你，有种别跑，立刻点「再来一局」让本猫复仇喵！",
        ],
        "ai_win": [
            "oωo 哈哈哈哈 EZ！！这盘赢得本猫毛毡都没起一丝球！建议先把难度调回「入门」回炉重造喵！略略略~",
            "oωo 轻松拿捏！就这水平还敢跟炎火村棋圣叫板？回去多啃两本棋谱再来送分吧喵！哈哈哈哈！",
        ],
        "taunt_win_streak": [
            "oωo 已经 {streak} 连胜啦！！笑出蓝眼泪了喵！今天你是专门来给本猫刷胜率的慈善家吗？菜就多练喵！",
            "oωo 连续 {streak} 局被一只玩偶猫按在棋盘上摩擦！快点认本猫当师父吧，略略略~",
        ],
        "draw": [
            "oωo 切~ 居然让你苟住一盘和棋！算你命大，再来一局绝对不放过你喵！",
        ],
        "resign": [
            "oωo 啊？这就投啦？我大爆桶刚举过头顶你人就没了？真没劲儿，快点「再来一局」继续挨揍喵！",
        ],
    },
    "gilgamesh": {
        "start": [
            "呵，区区杂修也敢坐到本王对面执子？准许你先走，省得三回合就死得太难看。",
            "无聊透顶的午后，就拿你这拙劣的棋艺来替本王解闷吧，杂修！",
        ],
        "taunt_opening": [
            "居然妄自尊大到挑选高难度直面英雄王？哈哈哈，待会儿输得跪地求饶时可别哭出来，杂修！",
            "很好！就让本王用王之财宝般的绝杀，好好教导你什么叫天壤之别！",
        ],
        "thinking": [
            "唔…容本王挑选一种最能羞辱你的赢法。",
            "全知全能之星早已看穿你那可笑的小算盘…",
        ],
        "ai_move": [
            "随便落下一子，你这凡人怕是又要绞尽脑汁了吧？",
            "这一手你看得懂吗？看不懂也无妨，反正结局早已注定。",
        ],
        "taunt_sly": [
            "噗哈哈，就凭刚才那一步软绵绵的臭棋，你也配站在本王面前？",
            "杂修，你落子的手是不是在发抖？连王的余威都承受不住吗？",
            "真是一步令本王发笑的蠢招，你确定自己带了脑子来下棋？",
        ],
        "capture": [
            "哈哈哈！白白奉上的大子，简直像路边主动滚进王之财宝的石子一样廉价！",
            "杂修！送子送到这种地步，莫非你想靠贿赂让本王网开一面？痴心妄想！",
        ],
        "check": [
            "将军！！哈哈哈，看看你那主将抱头鼠窜的丑态！愉悦，真是太愉悦了！",
            "乖离之锋已架在颈上——将军！跪下认输还是垂死挣扎，选一个吧杂修！",
        ],
        "threat": [
            "绝杀之网已然收紧！怎么样，感受到绝望的滋味了吗，杂修？",
        ],
        "taunt_idle": [
            "喂，杂修！思考得连灵魂都要出窍了吗？区区一步棋至于让你汗流浃背至此？",
            "本王的耐心可不是无穷的！莫非你已经在棋盘前彻底死机，连认输的力气都没了？",
            "哼，磨蹭这么久，是准备靠拖延时间把本王熬走吗？真是令人作呕的拙劣小计！",
        ],
        "taunt_advantage": [
            "哈哈哈！局势早已彻底崩盘！你竟还厚颜无耻地妄想翻盘？真是滑天下之大稽！",
            "如此悬殊的差距，本王闭着眼随手落子都能将你碾成齑粉！",
        ],
        "taunt_blunder": [
            "哈哈哈哈哈！！愚蠢！何等惊世骇俗的臭棋！本王千年人生都罕见如此自寻死路之辈！",
            "破绽大到足以开进天之舟！杂修，你莫非是拿脚趾在操纵鼠标吗？",
        ],
        "taunt_undo_1": [
            "呵，居然在王的面前乞求悔棋？真是丢尽了凡人的颜面！姑且大发慈悲赏你这一次！",
        ],
        "taunt_undo_many": [
            "第 {n} 次悔棋？！厚颜无耻之极！再妄图亵渎时间法则，本王便连你的棋盘一并轰碎！",
            "哈哈哈哈！第 {n} 次反悔！看来你的自尊心比路边的泥土还要不值钱啊，杂修！",
        ],
        "taunt_hint": [
            "哈哈哈哈！竟然向本王乞讨破局之法？也罢，赏你一条生路，免得赢得太过无趣！",
        ],
        "taunt_bluster": [
            "哼！区区一子不过是本王故意施舍给你的诱饵！竟然沾沾自喜起来，真是鼠目寸光！",
            "休得猖狂，杂修！本王连一成认真都未曾拿出，不过是让你尝点甜头罢了！",
        ],
        "taunt_poke_reply": [
            "放肆！！棋艺不精便想靠嘴硬找回场子？杂修，恼羞成怒的模样实在太过滑稽了！哈哈哈！",
            "哦？被本王说中痛处急眼了？就你这点器量，再练一百年也赢不了本王半子！",
        ],
        "taunt_poke_many": [
            "竟敢连续挑衅本王 {pokes} 次？！好啊，待会儿把你杀得片甲不留时，可别哭着点悔棋，杂修！",
        ],
        "pass": [
            "胜负早无悬念，本王便停这一手，省得继续欺凌弱小。",
        ],
        "player_win": [
            "什…？！竟然真被你这杂修钻了空子！哼，不过是本王一时大意罢了！立刻再来一局，休想逃跑！",
        ],
        "ai_win": [
            "哈哈哈哈！不堪一击！杂修，建议调回「入门」档去跟泥人练习几年再来挑战本王！",
        ],
        "taunt_win_streak": [
            "已连斩你 {streak} 局！连败成这样还不肯低头，倒也算是条有骨气的败犬，哈哈哈！",
        ],
        "draw": [
            "哼，侥幸逼出和棋罢了，莫要得意忘形！",
        ],
        "resign": [
            "哈哈哈，终于认清自己与王的差距而投降了吗？滚去复盘，随时再来挨打！",
        ],
    },
    "godzilla": {
        "start": [
            "嗷呜——怪兽王驾到！先说好，待会儿棋盘被我踩碎了可别哭鼻子！",
        ],
        "taunt_opening": [
            "吼哈哈哈！高难度模式背鳍红莲充能完毕，准备迎接原子吐息级的降维碾压吧小不点！",
        ],
        "thinking": [
            "嗯咕…正在寻找最适合一脚踩扁你的落点…",
        ],
        "ai_move": [
            "咚！怪兽王随便跺一脚，你那防线是不是已经开始裂缝啦？",
        ],
        "taunt_sly": [
            "嗷？你刚才那步是在给怪兽王挠痒痒吗？力道太轻咯，略略略~",
            "吼哈哈！小不点手都在抖，不会已经被怪兽王的气场吓腿软了吧？",
        ],
        "capture": [
            "嗷呜！嘎嘣脆一口吞掉！这么大颗子白送进嘴里，怪兽王吃得超开心！菜就多练！",
        ],
        "check": [
            "吼——原子吐息直接锁定主将！将军！快抱头鼠窜吧小人类！",
        ],
        "threat": [
            "背鳍闪爆蓝光啦！下一回合直接清场，你拿什么挡呀？哈哈哈哈！",
        ],
        "taunt_idle": [
            "嗷？想这么久，怪兽王都要在棋盘上盖被子睡大觉啦！鼠标坏了吗小不点？",
            "盯——汗流浃背了吧！实在不行喊声「怪兽王万岁」，我考虑放你一马！",
        ],
        "taunt_advantage": [
            "吼哈哈哈！全盘都是怪兽王的地盘！你那几颗小棋子看着真可怜呀，略略略~",
        ],
        "taunt_blunder": [
            "噗嗷哈哈哈哈！笑得背鳍都在抖！这步臭棋是专门给怪兽王加餐的吗？快悔棋吧！",
        ],
        "taunt_undo_1": [
            "哼哼，人类果然最爱读档耍赖！行吧，准你用一次时光倒流！",
        ],
        "taunt_undo_many": [
            "第 {n} 次悔棋！！人类不要面子啦哈哈哈哈！再悔我一口吐息把悔棋键融化咯！",
        ],
        "taunt_hint": [
            "居然厚着脸皮找怪兽王当军师？诺，照着亮的地方走，菜就多学着点！",
        ],
        "taunt_bluster": [
            "咕嗷！才不是失误，只是怪兽王爪子太大按偏了半格！马上十倍讨回来！",
        ],
        "taunt_poke_reply": [
            "吼！！破防急眼啦？！赢不了怪兽王就开始戳肚子，小不点真输不起，略略略~",
        ],
        "taunt_poke_many": [
            "连戳怪兽王 {pokes} 下！好好好，红莲模式彻底激活，下步棋绝对把你掀翻！",
        ],
        "pass": [
            "踩够地盘咯，先停一手看你还能折腾出啥花样~",
        ],
        "player_win": [
            "呜嗷？！居然被小人类偷鸡赢了一盘？！不算不算，我爪子滑了，马上再来一局！",
        ],
        "ai_win": [
            "吼哈哈哈哈 EZ！！怪兽王无敌！快去调回「入门」档练练手再来吧！",
        ],
        "taunt_win_streak": [
            "连赢 {streak} 局啦！怪兽王今天就是棋盘大魔王，嗷呜哈哈哈！",
        ],
        "draw": [
            "平手！哼，算你逃过一劫，再来！",
        ],
        "resign": [
            "这就举白旗跑路啦？怪兽王刚热完身呢，快点再来一局！",
        ],
    },
    "default": {
        "start": [
            "棋盘摆好啦~ 先提醒一下，等会儿输得太难看可别摔鼠标哦，杂鱼♪",
            "来下棋咯！我会尽量收着点力气，免得十步就把你打自闭呢~ 略略略！",
        ],
        "taunt_opening": [
            "哇哦~ 居然敢直接选高难度挑战我？自信过头也是种可爱呢，待会儿可别哭着点悔棋哟♡",
            "来吧来吧，我已经准备好把你按在棋盘上花式摩擦啦~ 菜鸟加油♪",
        ],
        "thinking": [
            "唔…让我想想走哪步能把你气得血压拉满呢♪",
            "嗯哼~ 你的小算盘隔着屏幕我都看得一清二楚哦…",
        ],
        "ai_move": [
            "随便点了一步，你不会连这种程度都要想半天吧？",
            "落子咯~ 友情提示：你的防守漏洞大得都能走马车了呢♪",
        ],
        "taunt_sly": [
            "就这？就这？刚才那步棋确定不是闭着眼睛蒙的吗~ 略略略！",
            "哎呀，怎么越下眉头皱得越紧啦？是不是发现自己快没路走了呀♡",
            "轻松~ 感觉我一边喝奶茶一边下都能稳赢你呢♪",
        ],
        "capture": [
            "噗哈哈！这么大一颗子白送上门，你是对面派来给我送温暖的吗？笑纳啦♡",
            "菜就多练~ 谢谢老板慷慨赠送，吃得真香！略略略！",
        ],
        "check": [
            "将军啦♪ 哈哈哈哈看你手忙脚乱护驾的样子，简直太下饭了！",
            "将军！快跑呀快跑呀，我看你还能躲到棋盘外头去不成？",
        ],
        "threat": [
            "危险警告~ 你的防线已经千疮百孔咯，接得住我这波连招吗杂鱼？",
        ],
        "taunt_idle": [
            "喂~ 思考这么久 CPU 烧干了吗？鼠标焊在桌面上了还是在偷偷搜攻略呀♪",
            "怎么不说话了？汗流浃背了吧！实在下不出来旁边有「认输」键哦，不用谢♡",
            "嘀嗒嘀嗒…我都快喝完两壶红茶了，你到底下不下嘛？不会已经彻底懵了吧！略略略~",
        ],
        "taunt_advantage": [
            "大优势碾压局♪ 现在投降还能保住最后一点体面哦，真的不考虑一下吗杂鱼♡",
            "就这水平还想翻盘？闭着眼睛都能赢你啦，哈哈哈哈！",
        ],
        "taunt_blunder": [
            "噗哈哈哈哈哈！！停一下让我笑完！刚才那步臭棋是用脚趾头点出来的吗？",
            "天哪好大一个漏勺！旁边「悔棋」键已经在闪闪发光召唤你咯，快按吧我不笑你（才怪）♪",
        ],
        "taunt_undo_1": [
            "哎哟~ 刚才不是还很嚣张吗，怎么光速悔棋啦？行吧，让让你这小菜鸟一次♡",
        ],
        "taunt_undo_many": [
            "这都第 {n} 次悔棋啦！！悔棋键都要被你按冒火星了，玩策略棋还能无限读档的吗哈哈哈哈！",
            "第 {n} 次反悔！脸皮这么厚，怪不得下棋都不怕丢人呢~ 略略略♪",
        ],
        "taunt_hint": [
            "噗~ 打不过我还厚着脸皮找我抄作业？叫声师父，我就勉为其难指给你看哦♡",
        ],
        "taunt_bluster": [
            "呜…才、才不是我走漏了！那叫高阶战略弃子，你这种段位当然看不懂啦！哼！",
            "切~ 瞎猫碰上死耗子蒙对一步而已，别得意太早，下一手立刻讨回来！",
        ],
        "taunt_poke_reply": [
            "急了急了急了♪ 棋盘上赢不了就开始狂点按钮撒气，破防的样子好可爱呀杂鱼♡",
            "略略略略~ 光嘴硬有什么用，有本事赢我一局再说话呀菜鸟！",
        ],
        "taunt_poke_many": [
            "都戳我 {pokes} 次了！你这暴躁手速要是分一半给大脑，也不至于输得这么惨吧哈哈哈哈♪",
        ],
        "pass": [
            "已经赢定咯，我先停一手看你还能折腾出什么水花~",
        ],
        "player_win": [
            "诶？！居然真让你赢了一盘？！…切、只是我刚才走神放水了而已！有种点「再来一局」，马上把你赢回来！",
        ],
        "ai_win": [
            "哈哈哈哈 EZ♪ 赢得也太轻松了吧！要不要先调回「入门」档练练手感再回来呀，杂鱼♡",
        ],
        "taunt_win_streak": [
            "已经连赢你 {streak} 局啦！今天简直把你拿捏得死死的，还要继续给我送连胜吗♪ 略略略~",
        ],
        "draw": [
            "哼，算你勉强守住一盘和棋，下次可不会这么好运咯~",
        ],
        "resign": [
            "哈哈这就认输啦？真没骨气~ 快点「再来一局」继续陪我玩嘛♪",
        ],
    },
}


def _skin_bucket(skin_id: str) -> str:
    sid = (skin_id or "").lower()
    if sid == "kit_t":
        return "kit_t"
    if "gilgamesh" in sid:
        return "gilgamesh"
    if "godzilla" in sid:
        return "godzilla"
    return "default"


def pick_voice(skin_id: str, event: str, **fmt: Any) -> str:
    bucket = _skin_bucket(skin_id)
    bank = _VOICE_BANK[bucket]
    lines = bank.get(event) or _VOICE_BANK["default"].get(event) or ["轮到你落子啦~"]
    raw = random.choice(lines)
    if fmt:
        try:
            return raw.format(**fmt)
        except Exception:
            return raw
    return raw


def build_taunt_payload(kind: str) -> dict[str, Any]:
    spec = TAUNT_SPEC.get(kind, TAUNT_SPEC["poke"])
    return {
        "is_taunt": True,
        "kind": kind,
        "badge": spec["badge"],
        "pop_text": random.choice(spec["pops"]),
        "pose": spec["pose"],
        "cutin": bool(spec["cutin"]),
        "shake": bool(spec["shake"]),
        "sound": spec["sound"],
    }


class BoardGameManager:
    """管理当前对局会话、SQLite 战绩持久化、实时局面评估与并发安全的异步 AI 思考."""

    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path = db_path or get_db_path()
        self._lock = threading.RLock()
        self._session_id: str = ""
        self._game: GomokuGame | GoGame | ChessGame | XiangqiGame | None = None
        self._result_recorded: bool = False
        self._ai_busy: bool = False
        self._undo_count: int = 0
        self._hint_count: int = 0
        self._last_eval: float = 0.0
        self._ai_win_streak: int = 0
        self._poke_count: int = 0
        self._init_db()
        self.new_game("gomoku", "medium", "black")

    def _connect(self) -> sqlite3.Connection:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self._db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS board_game_stats (
                    game_id TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    wins INTEGER NOT NULL DEFAULT 0,
                    losses INTEGER NOT NULL DEFAULT 0,
                    draws INTEGER NOT NULL DEFAULT 0,
                    updated_at REAL NOT NULL DEFAULT 0,
                    PRIMARY KEY (game_id, difficulty)
                )
                """
            )

    def _eval_ai_advantage_unlocked(self) -> float:
        g = self._game
        if g is None:
            return 0.0
        try:
            if isinstance(g, GomokuGame):
                raw = _gomoku_eval(g.board, g.ai_color)
                if raw >= 400_000:
                    return 95.0
                if raw <= -400_000:
                    return -95.0
                return max(-90.0, min(90.0, raw / 1200.0))
            if isinstance(g, GoGame):
                if len(g.move_history) < 8:
                    return 0.0
                sc = estimate_territory_and_score(g.board, g.size, g.komi, final_scoring=False)
                ai_black = g.ai_color == 1
                diff = (sc["black_score"] - sc["white_score"]) if ai_black else (sc["white_score"] - sc["black_score"])
                return max(-95.0, min(95.0, diff * 4.5))
            if isinstance(g, ChessGame):
                ai_white = not g.player_white
                raw = _chess_eval(g.board, ai_white)
                return max(-95.0, min(95.0, raw / 15.0))
            if isinstance(g, XiangqiGame):
                ai_red = not g.player_red
                raw = _xiangqi_eval(g.board, ai_red)
                return max(-95.0, min(95.0, raw / 20.0))
        except Exception:
            return 0.0
        return 0.0

    def evaluate_ai_advantage(self) -> float:
        with self._lock:
            return self._eval_ai_advantage_unlocked()

    def _record_outcome_once(self) -> str | None:
        if self._game is None or not self._game.is_game_over() or self._result_recorded:
            return None
        self._result_recorded = True
        winner = self._game.winner
        state = self._game.get_state()
        player_side = state["player_side"]
        if winner == "draw":
            outcome = "draw"
            dw, dl, dd = 0, 0, 1
            self._ai_win_streak = 0
        elif winner == player_side:
            outcome = "win"
            dw, dl, dd = 1, 0, 0
            self._ai_win_streak = 0
        else:
            outcome = "loss"
            dw, dl, dd = 0, 1, 0
            self._ai_win_streak += 1

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO board_game_stats (game_id, difficulty, wins, losses, draws, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(game_id, difficulty) DO UPDATE SET
                    wins = wins + excluded.wins,
                    losses = losses + excluded.losses,
                    draws = draws + excluded.draws,
                    updated_at = excluded.updated_at
                """,
                (self._game.game_id, self._game.difficulty, dw, dl, dd, time.time()),
            )
        return outcome

    def get_stats(self) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM board_game_stats").fetchall()
        by_game: dict[str, dict[str, dict[str, int]]] = {}
        totals = {"wins": 0, "losses": 0, "draws": 0}
        for r in rows:
            gid = str(r["game_id"])
            diff = str(r["difficulty"])
            w, l, d = int(r["wins"]), int(r["losses"]), int(r["draws"])
            by_game.setdefault(gid, {})[diff] = {"wins": w, "losses": l, "draws": d}
            totals["wins"] += w
            totals["losses"] += l
            totals["draws"] += d
        return {"by_game": by_game, "totals": totals}

    def get_banter_context(self) -> dict[str, Any]:
        with self._lock:
            return {
                "undo_count": self._undo_count,
                "hint_count": self._hint_count,
                "ai_win_streak": self._ai_win_streak,
                "poke_count": self._poke_count,
                "ai_advantage": round(self._eval_ai_advantage_unlocked(), 1),
            }

    def new_game(
        self,
        game_id: str,
        difficulty: str = "medium",
        player_side: str = "",
        board_size: int = 13,
    ) -> dict[str, Any]:
        gid = (game_id or "gomoku").strip().lower()
        if gid not in GAME_MAP:
            raise ValueError(f"不支持的棋类：{gid}")
        diff = (difficulty or "medium").strip().lower()
        if diff not in DIFF_MAP:
            diff = "medium"

        meta = GAME_MAP[gid]
        valid_sides = {s["id"] for s in meta["sides"]}
        side = player_side if player_side in valid_sides else meta["default_side"]

        with self._lock:
            self._session_id = uuid.uuid4().hex
            self._result_recorded = False
            self._ai_busy = False
            self._undo_count = 0
            self._hint_count = 0
            self._last_eval = 0.0
            if gid == "gomoku":
                self._game = GomokuGame(player_side=side, difficulty=diff)
            elif gid == "go":
                self._game = GoGame(player_side=side, difficulty=diff, board_size=int(board_size or 13))
            elif gid == "chess":
                self._game = ChessGame(player_side=side, difficulty=diff)
            elif gid == "xiangqi":
                self._game = XiangqiGame(player_side=side, difficulty=diff)
            return self.get_state()

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            assert self._game is not None
            st = self._game.get_state()
            st["session_id"] = self._session_id
            st["ai_busy"] = self._ai_busy
            st["undo_count"] = self._undo_count
            st["ai_win_streak"] = self._ai_win_streak
            return st

    def player_move(self, move: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            assert self._game is not None
            if self._game.is_game_over():
                raise ValueError("当前对局已结束，请开启新对局")
            if self._game.is_ai_turn():
                raise ValueError("当前轮到助手思考落子，请稍候")
            eval_before = self._eval_ai_advantage_unlocked()
            info = self._game.apply_move(move)
            eval_after = self._eval_ai_advantage_unlocked()
            eval_delta = eval_after - eval_before
            self._last_eval = eval_after
            outcome = self._record_outcome_once()
            st = self.get_state()
            return {
                "state": st,
                "move_info": info,
                "outcome": outcome,
                "eval_after": round(eval_after, 1),
                "eval_delta": round(eval_delta, 1),
            }

    def compute_and_apply_ai_move(self) -> dict[str, Any]:
        with self._lock:
            assert self._game is not None
            if self._game.is_game_over() or not self._game.is_ai_turn():
                return {"skipped": True, "state": self.get_state(), "move_info": None, "outcome": None}
            if self._ai_busy:
                return {"skipped": True, "state": self.get_state(), "move_info": None, "outcome": None}
            self._ai_busy = True
            sid = self._session_id
            eval_before = self._eval_ai_advantage_unlocked()
            game_copy = copy.deepcopy(self._game)

        t0 = time.perf_counter()
        try:
            if isinstance(game_copy, (GomokuGame, GoGame)):
                ai_mv = game_copy.choose_move(game_copy.ai_color)
            elif isinstance(game_copy, ChessGame):
                ai_mv = game_copy.choose_move(not game_copy.player_white)
            else:
                ai_mv = game_copy.choose_move(not game_copy.player_red)
        finally:
            elapsed_ms = int((time.perf_counter() - t0) * 1000)

        with self._lock:
            if self._session_id != sid or self._game is None or not self._game.is_ai_turn():
                self._ai_busy = False
                return {"skipped": True, "state": self.get_state(), "move_info": None, "outcome": None}
            try:
                info = self._game.apply_move(ai_mv)
                eval_after = self._eval_ai_advantage_unlocked()
                eval_delta = eval_after - eval_before
                self._last_eval = eval_after
                outcome = self._record_outcome_once()
                st = self.get_state()
                return {
                    "skipped": False,
                    "state": st,
                    "move": ai_mv,
                    "move_info": info,
                    "outcome": outcome,
                    "think_ms": elapsed_ms,
                    "eval_after": round(eval_after, 1),
                    "eval_delta": round(eval_delta, 1),
                    "ai_win_streak": self._ai_win_streak,
                }
            finally:
                self._ai_busy = False

    def compute_hint(self) -> dict[str, Any]:
        with self._lock:
            assert self._game is not None
            if self._game.is_game_over() or self._game.is_ai_turn():
                raise ValueError("当前不是玩家行棋回合")
            self._hint_count += 1
            hint_count = self._hint_count
            game_copy = copy.deepcopy(self._game)

        if isinstance(game_copy, (GomokuGame, GoGame)):
            mv = game_copy.choose_move(game_copy.player_color, difficulty="hard")
        elif isinstance(game_copy, ChessGame):
            mv = game_copy.choose_move(game_copy.player_white, difficulty="hard")
        else:
            mv = game_copy.choose_move(game_copy.player_red, difficulty="hard")
        return {"move": mv, "game": game_copy.game_id, "hint_count": hint_count}

    def undo(self) -> dict[str, Any]:
        with self._lock:
            assert self._game is not None
            if not self._game.can_undo():
                raise ValueError("目前还没有可以悔棋的步骤")
            self._game.undo_one()
            if self._game.is_ai_turn() and self._game.can_undo():
                self._game.undo_one()
            self._undo_count += 1
            self._result_recorded = False
            self._ai_busy = False
            self._session_id = uuid.uuid4().hex
            self._last_eval = self._eval_ai_advantage_unlocked()
            return self.get_state()

    def resign(self) -> dict[str, Any]:
        with self._lock:
            assert self._game is not None
            if self._game.is_game_over():
                return {"state": self.get_state(), "outcome": None}
            player_side = self._game.get_state()["player_side"]
            self._game.resign(player_side)
            outcome = self._record_outcome_once()
            self._ai_busy = False
            self._session_id = uuid.uuid4().hex
            return {"state": self.get_state(), "outcome": outcome, "ai_win_streak": self._ai_win_streak}

    def register_poke(self) -> int:
        with self._lock:
            self._poke_count += 1
            return self._poke_count

    def estimate_score(self) -> dict[str, Any]:
        with self._lock:
            if not isinstance(self._game, GoGame):
                raise ValueError("形势判断仅适用于围棋")
            return self._game.estimate_score()
