"""Assisted installation for local developer clients.
Default dry-run; --apply invokes the normal client MCP settings command once.
No provider credentials, conversation access, auto-trust, or provider sign-in.
"""
import argparse, json, os, pathlib, shutil, subprocess, sys
from server import load
CLIENTS=('codex','claude','gemini')
def command(client, executable, python, server, metadata, synthetic):
    args=[python,server,'--metadata',metadata]
    if synthetic:args+=['--as-of','2026-12-25T00:00:00Z']
    if client=='codex': return [executable,'mcp','add','ai-runway','--',*args]
    if client=='claude': return [executable,'mcp','add','--transport','stdio','--scope','local','ai-runway','--',*args]
    if client=='gemini': return [executable,'mcp','add','--scope','project','--transport','stdio','ai-runway',python,server,'--',*args[2:]]
    raise ValueError('unsupported client')
def main():
    parser=argparse.ArgumentParser(description='Connect the AI Runway local MCP alpha to a developer client. Dry run by default.')
    parser.add_argument('--client',choices=CLIENTS,required=True)
    parser.add_argument('--metadata',default=str(pathlib.Path(__file__).with_name('fixture.json')),help='Explicit usage metadata JSON; bundled default is synthetic demo.')
    parser.add_argument('--apply',action='store_true',help='Run the normal client install command after checking existing servers.')
    a=parser.parse_args()
    root=pathlib.Path(__file__).resolve().parent;md=str(pathlib.Path(a.metadata).resolve(strict=True));meta=load(md);synthetic=meta['source_type']=='synthetic'
    executable=shutil.which(a.client)
    cmd=command(a.client,executable or a.client,sys.executable,str(root/'server.py'),md,synthetic)
    print("SYNTHETIC DEMO" if synthetic else "USER-IMPORTED METADATA")
    print("Installation is local; no live provider usage connection or auto-trust.")
    print(json.dumps(cmd,ensure_ascii=False))
    if not a.apply:return 0
    if not executable:raise SystemExit("Client not installed/on PATH. Install the vendor client first.")
    # Normal CLI listing, no automatic overwrite. List must succeed and not already contain name.
    verify=subprocess.run([executable,'mcp','list'],capture_output=True,text=True,timeout=30,shell=False)
    if verify.returncode!=0:raise SystemExit("Could not verify existing MCP settings; no change made.")
    if 'ai-runway' in verify.stdout.lower():raise SystemExit("Existing ai-runway entry detected; no overwrite. Remove it through the client if you choose to replace it.")
    result=subprocess.run(cmd,shell=False,timeout=60)
    if result.returncode!=0:raise SystemExit("Client reported a failed setup; inspect existing settings before retry.")
    print("Client configuration accepted. Reopen the client and confirm connected; do not use auto-trust.")
    return 0
if __name__=='__main__':raise SystemExit(main())
