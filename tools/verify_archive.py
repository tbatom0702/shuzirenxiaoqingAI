"""只读验证来源清单、JSON、Python语法及凭证特征，不运行历史制作脚本。"""
import ast,hashlib,json,re,tokenize
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TEXT={'.py','.json','.md','.txt','.html','.css','.js','.cjs','.csv','.srt','.ass','.svg'}
def read_text(p):
    raw=p.read_bytes()
    if raw.startswith((b'\xff\xfe',b'\xfe\xff')):return raw.decode('utf-16')
    return raw.decode('utf-8-sig')
def main():
    manifest=json.loads((ROOT/'archive/source-manifest.json').read_text(encoding='utf-8'))
    errors=[];secret_hits=[];counts={'source_files':len(manifest['files']),'json':0,'python':0,'text_scanned':0}
    for item in manifest['files']:
        p=ROOT/item['path']
        if not p.is_file():errors.append({'path':item['path'],'type':'missing'});continue
        if p.stat().st_size!=item['bytes'] or hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:errors.append({'path':item['path'],'type':'source_hash_mismatch'})
    # 仅报告候选的位置，不把可能的凭证值打印到日志中。
    patterns=[('github_token',r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})\b'),('openai_key',r'\bsk-(?:proj-)?[A-Za-z0-9_-]{35,}\b'),('hf_token',r'\bhf_[A-Za-z0-9]{25,}\b'),('private_key',r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),('credential_url',r'https?://[^\s/<>"\x27]+:[^\s/<>"\x27]+@')]
    for p in sorted(ROOT.rglob('*')):
        if not p.is_file() or '.git' in p.relative_to(ROOT).parts:continue
        rel=p.relative_to(ROOT).as_posix()
        if p.stat().st_size>=95*1024*1024:errors.append({'path':rel,'type':'oversize'})
        if p.suffix.lower() not in TEXT:continue
        try:text=read_text(p)
        except UnicodeError:
            errors.append({'path':rel,'type':'text_decode'});continue
        counts['text_scanned']+=1
        if p.suffix=='.json':
            try:json.loads(text);counts['json']+=1
            except Exception as e:errors.append({'path':rel,'type':'json','detail':str(e)})
        if p.suffix=='.py':
            try:
                with tokenize.open(p) as f:ast.parse(f.read(),filename=rel)
                counts['python']+=1
            except Exception as e:errors.append({'path':rel,'type':'python_syntax','detail':str(e)})
        for kind,pattern in patterns:
            for match in re.finditer(pattern,text):secret_hits.append({'path':rel,'line':text.count('\n',0,match.start())+1,'type':kind})
    # 全部归档必须拒绝带入可执行环境和大模型。
    blocked={'.safetensors','.ckpt','.onnx','.pth','.pt','.exe','.dll','.pyd','.pyc','.log'}
    for p in ROOT.rglob('*'):
        if p.is_file() and '.git' not in p.relative_to(ROOT).parts and (p.suffix.lower() in blocked or p.name=='.env' or p.name.startswith('.env.')):errors.append({'path':p.relative_to(ROOT).as_posix(),'type':'excluded_material'})
    return {'status':'PASSED' if not errors and not secret_hits else 'FAILED','counts':counts,'errors':errors,'credential_pattern_hits':secret_hits,'models_or_environment_uploaded':False,'history_scripts_executed':False,'limits':'仅哈希、格式、语法及有限凭证特征扫描；不等同于全量漏洞审计、依赖CVE验证或动态分析。'}
if __name__=='__main__':
    report=main();print(json.dumps(report,ensure_ascii=False,indent=2));raise SystemExit(0 if report['status']=='PASSED' else 1)
