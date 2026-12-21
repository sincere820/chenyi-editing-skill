"""Build primary style gallery and retain historical IDs in a legacy section."""
import csv,html,json
from pathlib import Path
from urllib.parse import quote
ROOT=Path(__file__).resolve().parents[1]/'styles'
def main():
 registry=json.loads((ROOT/'index.json').read_text(encoding='utf8'));rows=registry['styles'];seen=set();primary=[];legacy=[];candidates=[];candidate_md=[];cards=[]
 default=next(r for r in rows if r['id']==registry['default_style'])
 md=['# 陈一剪辑风格索引','',f"默认：**{default['name']}**（{default['id']}），沿用既有默认视觉。",'', '直接说名称即可调用。成片版本V5/V7是历史来源，不等于风格名称。','', '| 调用名称 | 编号 | 标题字体 | 字幕字体 | 边框 | 效果图 |','|---|---|---|---|---|---|']
 for r in rows:
  if r['id'] in seen:raise ValueError('Duplicate ID')
  seen.add(r['id'])
  for field in ['profile','preview']:
   p=(ROOT/r[field]).resolve()
   if ROOT.resolve() not in p.parents or not p.is_file():raise ValueError('Missing '+field)
  if r.get('visibility')=='legacy':legacy.append(r);continue
  draft=r.get('status')=='draft'
  (candidates if draft else primary).append(r);p=json.loads((ROOT/r['profile']).read_text(encoding='utf8'));title=next(x['font_key'] for x in p['text_layers'] if x['role']=='title');caption=next(x['font_key'] for x in p['text_layers'] if x['role']=='caption');frame={'none':'无额外边框','gold_geometry':'金色几何图框','black_texture':'黑色纹理图框','native_mask_overlay':'原图与原蒙版组合（测试）'}[p['frame']['kind']]
  (candidate_md if draft else md).append(f"| {r['name']} | {r['id']} | {title} | {caption} | {frame} | [查看]({quote(r['preview'])}) |")
  call=('测试待确认，确认后再正式调用' if draft else '这条用'+r['name']+'剪辑')
  colors='上白下青' if r['id'] in {'CY-015','CY-016'} else '上白下黄'
  cards.append(f'<article><a href="{quote(r["preview"])}"><img src="{quote(r["preview"])}" alt="{html.escape(r["name"])} 实际渲染"></a><div><small>{r["id"]} · v{r["version"]} · {"测试待确认" if draft else "已确认"}</small><h2>{html.escape(r["name"])}</h2><p>{html.escape(r["description"])}</p><dl><dt>标题</dt><dd>{title}，{colors}</dd><dt>字幕</dt><dd>{caption}，白色</dd><dt>图框</dt><dd>{frame}</dd><dt>阴影</dt><dd>黑色 · 100% · 模糊15% · 距离5 · −45°</dd></dl><p class="call">{call}</p><a href="{quote(r["profile"])}">参数配置</a> · <a href="{quote(r["folder"]+"/说明.md")}">说明</a></div></article>')
 if candidates:md+=['','## 后四套测试候选（待确认）','','不替换已确认的前四套。普通调用会拒绝draft；测试预览需显式`--allow-draft`。','','| 名称 | 编号 | 标题字体 | 字幕字体 | 背景 | 测试图 |','|---|---|---|---|---|---|',*candidate_md]
 md+=['','阴影参数适用于原模板启用阴影的文字；原模板底部/竖排说明未启用阴影时保持关闭。效果图为真实字体重新渲染，不是成片截图。','', '## 历史编号兼容','', '仅供明确按旧ID复现旧项目，不列入新的八套主选项。','']
 for r in legacy:md.append(f"- {r['id']}：{r['name']}，保留旧参数，不自动替换历史项目。")
 md+=['','## 实现与边界','', '八套均登记真实字体指纹、原文字材质快照、布局、原图框和本地渲染入口。字体文件不随公开技能包分发；本机从缓存或assets_fonts读取，缺失时停止，不静默回退。','', 'UI模糊15%按用户截图记录；本地高斯模糊是单独校准值，不宣称等同剪映百分比。原生身份小字保留0.5秒打字机入场；本地静态预览不展示动画。','']
 for r in primary+candidates:md.append(f"![{r['name']}{'（测试）' if r['status']=='draft' else ''}]({quote(r['preview'])})\n")
 (ROOT/'风格索引.md').write_text('\n'.join(md),encoding='utf8')
 with (ROOT/'风格索引.csv').open('w',encoding='utf-8-sig',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=['id','name','version','status','visibility','folder','profile','preview','description'],extrasaction='ignore',lineterminator='\n');writer.writeheader();writer.writerows(rows)
 page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>陈一剪辑｜风格测试与索引</title><style>*{box-sizing:border-box}body{margin:0;background:#f3f2ed;color:#202329;font:16px/1.7 system-ui,sans-serif}main{max-width:1180px;margin:48px auto;padding:0 24px}h1{font-size:38px}header p,footer{color:#62666b}article{display:grid;grid-template-columns:38% 1fr;gap:36px;background:white;padding:26px;margin:28px 0;border-radius:16px}img{width:100%;display:block}small{color:#7a652b}h2{font-size:30px}dl{display:grid;grid-template-columns:62px 1fr}dd{margin:0 0 12px}.call{background:#f3eedb;padding:14px}a{color:#786023}details{background:#e8e7e1;padding:20px}footer{padding:24px 0}@media(max-width:720px){article{grid-template-columns:1fr}h1{font-size:30px}}</style><main><header><small>CHENYI EDITING / CONFIRMED LIBRARY</small><h1>八套风格，按名称直接调用</h1>'''
 page+=f'<p>默认：<b>{default["name"]}</b>。V1保持既有默认视觉；两套升级版分别添加原金色几何、黑色纹理图框。</p><p>公开目录使用重新渲染的纯模板图，本地人物效果另存媒体库。</p></header>'+''.join(cards)
 page+='<details><summary>历史编号兼容</summary>'+''.join(f'<p>{r["id"]}｜{html.escape(r["name"])}：仅明确按旧ID调用。</p>' for r in legacy)+'</details><footer>本地渲染不等于剪映客户端原生导出。UI模糊度与本地模糊半径分别记录；原生动画与剪映界面效果仍需对应环境验收。</footer></main></html>'
 if candidates:page=page.replace('<h1>八套风格，按名称直接调用</h1>','<h1>四套已确认 · 四套测试候选</h1>').replace('draft ·','测试待确认 ·')
 (ROOT/'index.html').write_text(page,encoding='utf8');print(f'Indexed {len(primary)} primary + {len(candidates)} candidates + {len(legacy)} legacy styles')
if __name__=='__main__':main()
