"""锁定已确认的R2文案，提交开工方案；不运行媒体生成。"""
from pathlib import Path
import hashlib,json,html

ROOT=Path(__file__).resolve().parent
planpath=ROOT.parent/'参考视频拆解_20261201/02_确认节点与当前状态.json'
data=json.loads((ROOT/'04_文案与来源_R2.json').read_text(encoding='utf-8'))
scriptpath=ROOT/'03_完整口播文案_R2.txt'
script=scriptpath.read_text(encoding='utf-8-sig')
if hashlib.sha256(script.encode()).hexdigest()!=data['script_sha256']:
    raise RuntimeError('文案与R2登记内容不同，停止锁定，不能将变化后的文案视为已确认')
lock=ROOT/'G1_已确认_R2'
lock.mkdir(exist_ok=True)
assets=[]
for name in ['02_官方调研与配置清单_R2.txt','03_完整口播文案_R2.txt','04_文案与来源_R2.json']:
    src=ROOT/name;target=lock/name
    raw=src.read_bytes()
    if target.exists() and target.read_bytes()!=raw:raise RuntimeError('已锁定内容变化，禁止覆盖')
    target.write_bytes(raw)
    assets.append({'name':name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
approval={'gate':'G1','status':'confirmed','date':'2026-12-01','user_statement':'确认 R2 文案和素材计划','scope':'R2口播全文、Windows桌面端主线、约4—6分钟策划范围、待办清单示例及素材获取计划','confirmed_asset_files':assets,'not_approved':'开始配音、人物视频生成、正式素材制作与录制；仍需G2确认','note':'素材计划获批不代表素材已经录齐；R2正文锁定，实质改稿须再确认。'}
(lock/'确认记录.json').write_text(json.dumps(approval,ensure_ascii=False,indent=2),encoding='utf-8')
chapters=[
 ('01','00:00—00:15','开场','小青书房正面到腰部中景，左侧标题，底部字幕。','生成对应开场口播；复用V1.0四图与参数。'),
 ('02','00:15—00:50','入口、账号和用量','官方页面及当前客户端入口；两种登录方式对比卡。','补录官方入口；登录内容用示意或脱敏画面，不录凭证。'),
 ('03','00:50—01:35','文件夹、模型和权限','真实演示目录、模型选择和权限控件局部；高亮当前讨论项。','录制实际控件；只读展示，不更改用户真实配置。'),
 ('04','01:35—02:10','环境按项目准备','Git、Node.js、Python用途卡；展示检查结果。','先检查已安装工具；演示项目不引入外部服务或新依赖。'),
 ('05','02:10—02:50','一次把任务说清楚','完整任务输入，分段突出目标、资料、限制、验收四项。','用真实提示词和执行记录，不编造聊天截图。'),
 ('06','02:50—03:25','保存长期规则','项目说明与工具设置对比；AGENTS.md文本示意。','示例规则仅用于演示项目，不修改用户全局AGENTS.md或config.toml。'),
 ('07','03:25—04:05','验收和继续修改','真实待办页面操作：添加、完成、删除、刷新及修改检查。','G2后制作演示项目并核验；不虚构报错或修复。'),
 ('08','04:05—04:45','常见问题与进阶','四类故障卡，再展示Skills和MCP的用途图。','用明确标注的示意卡；不伪造实际账号报错。'),
 ('09','04:45—05:00','收尾','回到小青书房镜头，展示总结路线。','生成对应收尾口播，字幕与实际音频对齐。')]
scope={
 'version':'G2制作方案P1','gate':'G2','status':'awaiting_user_confirmation','script':'G1_已确认_R2/03_完整口播文案_R2.txt',
 'generation_authorized':False,'estimated_total_seconds':300,'timecode_notice':'策划估计，按实际Serena音频重新分配，不为凑时间变速或改写已确认正文。',
 'identity':'小青V1.0','voice':'Serena','scene':'书房','cost':'复用已有本地环境及模型，无已批准的付费服务或新增下载',
 'output':{'aspect':'16:9','canvas':'1920x1080','fps':25,'container':'MP4 / H.264 / AAC','face_generation':'原生1280x720；合成1080p不增加原生人脸细节'},
 'chapters':[{'id':i,'approx_time':t,'section':s,'visual':v,'material':m,'spoken':data['script'][idx]['spoken']} for idx,(i,t,s,v,m) in enumerate(chapters)],
 'next_gates':['G3初稿确认','G4定稿确认'],'publishing_authorized':False}
(ROOT/'06_制作分镜与执行范围_P1.json').write_text(json.dumps(scope,ensure_ascii=False,indent=2),encoding='utf-8')
text='''小青V2.0《Codex入门》｜开工确认方案P1
日期：2026-12-01
状态：G1已确认；G2待确认；当前未生成配音和视频。

一、已经锁定
用户明确确认R2文案和素材计划。正文及来源文件已复制到G1_已确认_R2，记录文件校验值。
以Windows桌面端为主，使用待办清单案例；目标受众为初次使用者。讲清配置、任务、验收与排错。
正文不擅自增删或改写；专有名词发音在试听中调整读法，若需要实质改稿则回到G1。

二、成片方案
标题：《Codex入门：装好以后怎么配，第一次任务怎么做》。
建议约5分钟，允许落在已确认的4—6分钟范围内；实际时间由配音和必要演示停留确定。
固定小青V1.0长相、Serena音色、书房和现有服装。人物主要用于开头与结尾，需要时插入短回镜或小窗；书房在小青出镜时保留，图解和演示可全屏。
横屏16:9、25fps，拟用1920×1080画布合成H.264/AAC MP4。人物片段仍用现有模型原生1280×720生成，不把后期合成1080p说成原生1080p人脸。
采用米白网格图解底、深色标题与圆角字幕条，重点用暖橙色；栏目统一改为“小青的AI实用课”，不使用参考作者标识。
不加入背景音乐，先保证教程旁白清楚；不另找付费素材或服务。如后续要加音乐，作为新素材提出确认。

三、分镜和素材安排
'''
text+='\n'.join(f'{i}｜{t}（估计）｜{s}\n画面：{v}\n获取方式：{m}\n' for i,t,s,v,m in chapters)
text+='''
四、G2确认后具体执行
1. 新建独立V2制作目录，引用已锁定文案和V1.0素材；不覆盖V1.0成片。
2. 检查并复用已有工具、模型和环境。准备干净的本地示例项目，不执行未知GitHub安装脚本，不安装新模型。缺少关键能力时先说明，再决定替代路线。
3. 按R2合成Serena配音，逐段检查完整性和专有名词发音。按真实音频长度建立时间线。
4. 制作并验证待办示例，录制真实可复现的界面/操作；登录、账户用量与权限设置只展示可脱敏的必要内容，不输入或录制真实密钥，不更改真实全局设置。
5. 原始录屏只取与教程相关区域；使用明确标识的示意图补充登录/故障分类，不冒充真实操作或官方界面。
6. 基于V1.0四张表情参考及已有WanGP/InfiniteTalk路线生成开场和收尾人物片段，动作克制；不重新生成定妆照，不叠加独立嘴眼贴片或瘦脸。
7. 分别制作步骤卡、对比图、重点标注和字幕，再用FFmpeg/现有工具合成初稿。若已有工具不能完成正式录屏，报告缺口或使用经确认的截图方案，不把图解当成实际录屏。
8. 自检后交付V2.0-D1初稿及问题清单，等待G3。G3通过后整理候选定稿，继续等待G4。

五、初稿检查标准
- 正文：所有已确认旁白完整，未增加未经确认的承诺；专有名词、数字与字幕核对。
- 演示：添加、勾选、删除、刷新保留均实际验证，说明已验证与未验证项；不把说明文字当成验证证据。
- 人像：人物帧与V1.0原照及四图比较，复查脸型、眼嘴比例、皮肤、牙齿、闪烁和拼接处。记录差异，不宣称逐帧完全一致。
- 同步：检查音频时长、拼接、口型和字幕，依据本片测量调整；不沿用上一条视频固定80ms校准量。
- 画面：教程文字可读，无网站播放器浮层、进度预览、隐私信息和未授权作者标识；小窗不遮挡操作点。
- 文件：帧率、编码、声道、画幅、完整解码和音量检查；最终全速播放复核。正式评估结果到制作后记录，当前没有测试通过声明。

六、资源与风险
优先复用已有本地模型和环境，无计划新增模型下载或付费调用。
数字人人脸仍有V1.0已知皮肤平滑和部分表情偏差风险；较短的人物片段便于逐段检查，但不是完全锁脸保证。
界面可能与官方文档示意不同，以录制时实测为准；若影响已确认文案的准确性，先提出改稿再继续。
人物生成和录屏用时尚未实测，不承诺固定完成时间。可读性优先，不用突然加速配音压时长。

七、现在需要确认的范围
“确认按P1开始制作”表示允许执行上述示例、正式素材录制、Serena配音、人物片段、图解字幕合成及自检，直到交付V2.0-D1。
它不代表初稿已通过，不代表定稿确认，不授权发布，不授权额外收费、新模型下载或修改真实账号/系统配置。
G2确认前仅整理规划文件。若你对时长、画幅、无配乐或人物出镜方式有修改，先修订P1，再开工。
'''
(ROOT/'05_详细分镜与开工确认方案_P1.txt').write_text(text,encoding='utf-8-sig')
rows=''.join('<tr>'+''.join('<td>'+html.escape(x)+'</td>' for x in row)+'</tr>' for row in chapters)
sections=''.join('<p>'+html.escape(x).replace('\n','<br>')+'</p>' for x in text.split('\n\n'))
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>小青V2.0｜开工确认P1</title><style>body{max-width:1100px;margin:36px auto;padding:0 24px;font:16px/1.85 "Microsoft YaHei",sans-serif;background:#f5f3ed;color:#263037}article{padding:32px;background:white;border-radius:12px}h1{font-size:28px}aside{padding:16px;background:#fff0d8;border-left:4px solid #ad7336}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:10px;border:1px solid #ddd;text-align:left}p{margin:22px 0}a{color:#255c83}@media print{body{margin:0;background:white}article{padding:0}}</style><article><h1>小青V2.0 · Codex入门 · 开工确认P1</h1><aside>第①步已确认。第②步等待你批准开始制作；当前未生成配音或视频。</aside><p><a href="G1_已确认_R2/03_完整口播文案_R2.txt">已锁定R2文案</a> · <a href="05_详细分镜与开工确认方案_P1.txt">完整制作方案</a></p><h2>分镜总览（时间为估计）</h2><table><tr><th>镜头</th><th>估计时间</th><th>章节</th><th>画面</th><th>素材安排</th></tr>'''+rows+'</table>'+sections+'</article></html>'
(ROOT/'00_打开阅读_开工确认P1.html').write_text(page,encoding='utf-8')
state=json.loads(planpath.read_text(encoding='utf-8-sig'))
state.update(status='G2_plan_P1_awaiting_start_confirmation',generation_authorized=False,g1_approval_record=str(lock/'确认记录.json'),g2_candidate=str(ROOT/'00_打开阅读_开工确认P1.html'))
for gate in state['gates']:
    if gate['id']=='G1':gate.update(status='confirmed',version='R2',user_statement=approval['user_statement'])
    if gate['id']=='G2':gate.update(status='pending',version='P1')
planpath.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8-sig')
print(json.dumps({'G1':'confirmed','G2':'pending','plan':str(ROOT/'00_打开阅读_开工确认P1.html'),'generation_started':False},ensure_ascii=True))
