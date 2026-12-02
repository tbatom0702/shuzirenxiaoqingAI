"""保存经官方资料核对的文案候选，不修改Codex配置或开始视频制作。"""
from pathlib import Path
import json,html,hashlib

ROOT=Path(__file__).resolve().parent
sources=[
 {'id':'S1','title':'官方快速开始','url':'https://learn.chatgpt.com/docs/quickstart','supports':'桌面安装、登录、工作位置和Codex入口；具体UI录制前复核。'},
 {'id':'S2','title':'登录与计费方式','url':'https://learn.chatgpt.com/docs/auth','supports':'ChatGPT登录与API Key登录是不同方式；API Key使用按API计费。'},
 {'id':'S3','title':'Windows桌面应用','url':'https://learn.chatgpt.com/docs/windows/windows-app','supports':'支持原生Windows/PowerShell；WSL2为可选路线；Git、Node.js、Python等工具的用途。'},
 {'id':'S4','title':'模型与思考档位','url':'https://learn.chatgpt.com/docs/models','supports':'选择可用模型和推理强度；先默认，复杂任务再提高，兼顾时间与用量。'},
 {'id':'S5','title':'权限与审批','url':'https://learn.chatgpt.com/docs/agent-approvals-security','supports':'技术访问范围与执行前审批是两种控制，不能将提示词当成技术权限隔离。'},
 {'id':'S6','title':'项目规则AGENTS.md','url':'https://learn.chatgpt.com/docs/agent-configuration/agents-md','supports':'持久项目指导、全局与项目层级；项目规则应简短准确。'},
 {'id':'S7','title':'配置基础','url':'https://learn.chatgpt.com/docs/config-file/config-basic','supports':'用户config.toml和项目覆盖；模型、权限和MCP等配置入口。'},
 {'id':'S8','title':'最佳实践','url':'https://learn.chatgpt.com/guides/best-practices','supports':'给目标、上下文、限制和验收条件；复杂任务先计划；验证并审阅修改。'},
 {'id':'S9','title':'自定义能力','url':'https://learn.chatgpt.com/docs/customization/overview','supports':'AGENTS.md存规则，Skills封装可复用流程，MCP连接外部系统。'},
 {'id':'S10','title':'CLI入门','url':'https://learn.chatgpt.com/docs/codex/cli','supports':'CLI是独立入口；npm是安装方式之一，不代表所有桌面用户先装Node.js。'}]
script=[
 ('01 开场', 'Codex装好了，接下来该配什么，怎么让它真正做出东西？今天小青用一个待办清单，把首次配置、提问、验收和常见问题串起来。你可以边看边做。'),
 ('02 入口、账号和用量', '先选好使用入口。这期以Windows桌面端为主，终端和编辑器扩展也能用。按当前官方指引，安装桌面应用，登录后选择Codex。接着确认登录方式：用ChatGPT账号登录，和使用API Key，是两种方式。API调用按API规则计费，不要把订阅额度和API余额混在一起；具体能用什么，看自己的账号页面。'),
 ('03 文件夹、模型和权限', '打开一个专门的项目文件夹，比如Codex练习。先让它说明当前工作目录，以及里面有哪些文件，确认没有选错位置。然后检查模型和思考档位：第一次先用可用的默认设置，任务复杂、需要深入排查时再提高。思考更久也会增加等待和用量。最后看权限：它能访问哪些位置，什么时候需要询问你，是两个不同设置。新手先保留默认保护，遇到具体需要再调整。'),
 ('04 环境按项目准备', '接下来检查项目环境。做网页可能需要Node.js，跑Python脚本需要Python；Git方便记录改动和回退。具体装哪些，要看项目。本次用普通HTML、CSS和JavaScript做页面，可以先用浏览器打开。Windows也能原生运行Codex，WSL不是人人都要先装。让它先检查已有工具、缺什么再列出来，能复用就复用。'),
 ('05 一次把任务说清楚', '现在提需求：在当前文件夹做一个待办清单网页，支持添加、勾选完成、删除，并保存到浏览器本地，刷新后还在。不使用外部服务。先列出方案和要创建的文件，等我确认再动手。这里要交代四件事：目标、相关资料、限制，以及怎样算完成。已有项目就附相关文件；修问题就给出报错和复现步骤。复杂任务可以先让它规划。'),
 ('06 保存长期规则', '如果你经常重复一些要求，可以在项目里准备AGENTS.md。把它理解成项目工作说明，例如使用中文、运行命令是什么、修改后怎么检查。内容保持短而具体。它提供行为指导，但不会自动限制程序的文件访问权限，真正的访问边界还要靠权限设置。config.toml则用来保存模型、权限等工具设置；第一次不必先复制整套高级配置。'),
 ('07 验收和继续修改', '确认方案后再开始。完成时要求它说明改了哪些文件，实际检查了什么，还有什么没验证。我们打开待办页面，试着添加任务、勾选、删除，再刷新。修改已有项目时，先保留备份或Git检查点。发现问题，把具体步骤和结果告诉它；想加功能，也一次改一个明确目标。页面能打开只是第一步，功能和数据保存还要逐项检查。'),
 ('08 常见问题与进阶', '遇到问题先分类：无法登录，检查账号、网络和原始报错；看不到文件，先核对工作目录和权限；命令找不到，检查项目运行环境；额度不足，到账号用量页面确认。不要一报错就重装所有东西。等这条流程用顺了，再按需要加Skills和MCP：Skills保存重复工作流程，MCP连接外部工具。它们可以扩展能力，但做第一个小项目不需要先全部配置。'),
 ('09 收尾', '记住这个顺序：登录，选文件夹，检查模型、权限和环境，给清楚任务，再验收结果。你可以先用这个待办清单跑通一遍，再换成自己的项目。')]
spoken='\n\n'.join(t for _,t in script)
count=sum('\u4e00'<=c<='\u9fff' for c in spoken)
config=[
 ('必需核对','客户端与登录','选一个入口，确认账号、工作区和计费方式','S1、S2'),
 ('必需核对','项目位置与上下文','确认实际工作目录，附相关文件或错误','S1、S8'),
 ('必需核对','模型和思考档位','知道当前选择即可，默认起步','S4'),
 ('必需核对','访问范围与审批','分别了解文件/网络范围和何时需确认','S5'),
 ('按项目准备','运行环境','Node.js、Python等由项目需要决定','S3'),
 ('强烈建议','版本与回退','实际改动前保留备份或Git检查点','S3、S8'),
 ('建议建立','AGENTS.md','保存简短的项目规则、命令与检查方式','S6'),
 ('需要时再配','config.toml','保存默认模型、审批和连接等配置','S7'),
 ('进阶选配','Skills、MCP、插件','重复流程或外部系统连接需要时再添加','S9'),
 ('可选路线','CLI、IDE、WSL2','按工作习惯选择，不把三套入口都作为必装','S3、S10')]
research='''Codex入门｜调研与内容重构 R2
日期：2026-12-01
状态：G1素材与文案候选；G2尚未确认；未生成配音或视频，未修改本机配置或安装任何工具。

改稿结论
上一版把重点放在“做第一个网页”，首次配置、环境判断、长期规则和故障处理不足。本版改为“最少配置→做事→验证→排错→按需扩展”。
第一条以Windows桌面端为主线，CLI和IDE只说明用途，不在一条片里分别演示三套安装。
资料主要来自当前官方指南；下表的优先级是本片编辑判断，不是官方强制安装顺序。
'''
research+='\n配置清单\n'+'\n'.join(f'{level}｜{name}｜{detail}｜依据{src}' for level,name,detail,src in config)
research+='''

应讲清的区别
1. ChatGPT账号使用与API Key调用：登录、额度及计费不能混为一谈。
2. 技术权限与审批策略：能做什么和何时询问分开说明。项目文件夹或AGENTS.md的文字不能代替技术访问限制。
3. 模型与思考档位：先看实际可用项，默认起步，不讲一个“人人必须选”的固定型号。
4. 软件入口与项目依赖：装桌面应用不等于要装npm、Python或WSL；项目要运行什么才决定补什么。
5. 文字规则与程序设置：AGENTS.md放工作规则，config.toml放工具配置，Skills封装流程，MCP接外部工具。
6. 能打开与做对了：展示实际行为检查，不能用“已完成”一句话代替验收。

本片范围与时长
候选口播约4—6分钟，属策划估计；实际长度以确认文案后的Serena配音和演示停留确定。信息量增加，不再强行塞回2—3分钟。
若希望控制到3分钟，建议将AGENTS.md、config.toml、Skills/MCP和详细排错另做下一集；不能靠突然加快Serena语速硬压时长。
本版不录制API Key输入、不展示账号隐私、不承诺固定价格/额度，不介绍第三方中转配置，不教关闭所有保护。
演示环境与项目尚未创建，具体操作入口和字幕术语在正式录制前按当时版本复核。

素材计划（全部状态如实记录）
已具备：小青V1.0原照及四图、Serena本地模型、人物生成与评估环境、参考片视觉结构分析、官方资料链接。
待录制：当前桌面入口、工作目录选择、模型和权限菜单、可用开发工具检查、演示任务输入、方案及执行、真实成果和检查过程。
待设计：配置清单图、四要素提问卡、AGENTS.md示意、故障分类卡、总结路线。
以上是候选素材计划，不称现有正式录屏已齐。未执行示例，不虚构报错或成功画面；示例出现真实问题时再决定是否保留修复过程。
语音读法建议：Codex读“扣德克斯”，AGENTS.md口播可说“项目说明文件”，MCP先读字母并紧接大白话解释；这是编辑建议，具体发音须合成试听确认。

建议图解镜头
开头：小青在书房提出问题。
配置：统一清单高亮账号、目录、模型、权限、环境，配真实界面局部。
任务：将目标、资料、限制、验收四项逐一突出。
规则：项目工作说明与工具设置并排示意。
验收：真实网页操作与改动列表。
排错：登录、目录、依赖、用量四类问题卡。
片尾：小青回镜或圆形书房小窗，保留V1.0身份与Serena。

调研限制
官方整本手册抓取辅助程序返回HTTP403；已改用可读取的官方具体主题页面核对。旧视频、搜索摘要或第三方配置不作为单独事实依据。
没有检查或改动用户的密钥、登录文件、config.toml。这里是在策划面向观众的教程，不是给本机执行配置。

确认规则
R1保留，R2为新的文案候选；本次修改请求不是G1确认，也不是G2开工批准。
请先审阅R2全文与素材计划。G1确认后，再提交详细分镜和制作安排请求G2；初稿G3、定稿G4继续保留。
'''
research+='\n官方资料（核验日期2026-12-01）\n'+'\n'.join(f"{s['id']} {s['title']}\n{s['url']}\n支持范围：{s['supports']}" for s in sources)
candidate='小青V2.0｜Codex入门口播候选 R2\n建议标题：《Codex入门：装好以后怎么配，第一次任务怎么做》\n状态：待G1确认；段落标题不朗读。\n\n'+'\n\n'.join(name+'\n'+body for name,body in script)
(ROOT/'02_官方调研与配置清单_R2.txt').write_text(research,encoding='utf-8-sig')
(ROOT/'03_完整口播文案_R2.txt').write_text(candidate,encoding='utf-8-sig')
payload={'version':'R2','topic':'Codex入门','status':'G1_pending','generation_authorized':False,'sources':sources,'script':[{'section':a,'spoken':b} for a,b in script],'approx_chinese_characters':count,'duration':'建议4—6分钟，未实测','script_sha256':hashlib.sha256(candidate.encode()).hexdigest()}
(ROOT/'04_文案与来源_R2.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
table=''.join('<tr>'+''.join('<td>'+html.escape(v)+'</td>' for v in row)+'</tr>' for row in config)
speech=''.join('<h3>'+html.escape(name)+'</h3><p>'+html.escape(body)+'</p>' for name,body in script)
links=''.join('<li>'+html.escape(s['id'])+' <a href="'+html.escape(s['url'])+'">'+html.escape(s['title'])+'</a>：'+html.escape(s['supports'])+'</li>' for s in sources)
page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>小青V2.0｜Codex入门文案 R2</title><style>body{max-width:1000px;margin:36px auto;padding:0 24px;background:#f4f2ec;color:#273138;font:16px/1.9 "Microsoft YaHei",sans-serif}article{background:white;border-radius:12px;padding:32px}h1{font-size:28px}h2{margin-top:36px}aside{background:#fff2d8;padding:16px;border-left:4px solid #aa7135}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:10px;border:1px solid #ddd;text-align:left}a{color:#285b80}li{margin:8px 0}@media print{body{margin:0;background:white}article{padding:0}}</style><article><h1>Codex入门：装好以后怎么配，第一次任务怎么做</h1><aside>小青V2.0 · 文案候选R2 · 等待素材与文案确认。当前未开始配音、录屏或人物视频生成。建议4—6分钟，实际以配音为准。</aside><p><a href="02_官方调研与配置清单_R2.txt">完整调研与素材计划</a> · <a href="03_完整口播文案_R2.txt">纯文本口播文案</a></p><h2>配置优先级</h2><table><tr><th>优先级</th><th>内容</th><th>做什么</th><th>依据</th></tr>'''+table+'</table><h2>完整候选口播</h2>'+speech+'<h2>官方来源</h2><ul>'+links+'</ul></article></html>'
(ROOT/'00_打开阅读_Codex入门_R2.html').write_text(page,encoding='utf-8')
statepath=ROOT.parent/'参考视频拆解_20261201/02_确认节点与当前状态.json'
state=json.loads(statepath.read_text(encoding='utf-8-sig'));state.update(status='G1_draft_R2_awaiting_user_confirmation',g1_candidate=str(ROOT/'00_打开阅读_Codex入门_R2.html'),script_version='R2',generation_authorized=False)
statepath.write_text(json.dumps(state,ensure_ascii=False,indent=2),encoding='utf-8-sig')
print(json.dumps({'chinese_characters':count,'html':str(ROOT/'00_打开阅读_Codex入门_R2.html'),'script':str(ROOT/'03_完整口播文案_R2.txt'),'research':str(ROOT/'02_官方调研与配置清单_R2.txt'),'status':'G1_pending'},ensure_ascii=True))
