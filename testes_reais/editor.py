"""O editor da v4.0 de verdade (ticket 14): marca na tela o clique, a cor e a área de referência numa janela-alvo, monta um fluxo com clique,
condições de cor, texto (OCR) e imagem e um "Repetir até" de variável, fecha o editor com alterações (Cancelar, depois Salvar; e Descartar),
executa conferindo o que a janela-alvo recebeu, e executa um fluxo de outra resolução, que troca a tela e a restaura.
Mexe no mouse, no teclado e na resolução: o PC precisa estar livre."""
import ctypes, json, sys, tempfile, threading, time, traceback
sys.stdout.reconfigure(errors="replace")  # as linhas do histórico têm "→", que o console cp1252 não escreve
from pathlib import Path
import lib, webview
import clicker_bot.app as ap
pasta=Path(tempfile.mkdtemp()); (pasta/'gravacoes').mkdir(); orig=ap.App.__init__; ref=[]
def init(self,d,p,*n,**k): ref.append(self); orig(self,d,pasta,*n,**k)
ap.App.__init__=init; start=webview.start; F9=0x78; falhas=0
def confere(nome,ok,*extra):
    global falhas; falhas+=not ok; print('ok   ' if ok else 'FALHA',nome,*extra,flush=True)
def esperar(cond,limite=15):
    fim=time.time()+limite
    while time.time()<fim:
        try:
            if cond(): return True
        except Exception: pass
        time.sleep(.1)
    return False
def mouse(f): lib.mandar(lib.INPUT(type=0,value=lib.INPUT_union(mi=lib.MOUSEINPUT(dwFlags=f)))); time.sleep(.05)
def cursor(x,y): lib.u.SetCursorPos(int(x),int(y))
def arrastar(a,b,passos=12):
    cursor(*a); time.sleep(.2); mouse(2)
    for i in range(1,passos+1): cursor(a[0]+(b[0]-a[0])*i/passos,a[1]+(b[1]-a[1])*i/passos); time.sleep(.03)
    time.sleep(.1); mouse(4); time.sleep(.3)
def alca(j): return j.native.Handle.ToInt32()
def ponto(j,sel):
    x,y=j.evaluate_js(f"(()=>{{const c=document.querySelector({json.dumps(sel)}).getBoundingClientRect();return [(c.x+c.width/2)*devicePixelRatio,(c.y+c.height/2)*devicePixelRatio]}})()")
    p=lib.w.POINT(round(x),round(y)); lib.u.ClientToScreen(alca(j),ctypes.byref(p)); return p.x,p.y
def clicar(j,sel,pausa=.8): lib.clique(*ponto(j,sel)); time.sleep(pausa)
def fechar_pelo_x(j):
    r=lib.w.RECT(); lib.u.GetWindowRect(alca(j),ctypes.byref(r)); lib.clique(r.right-25,r.top+22); time.sleep(1.5)
def aberto(j,sel): return j.evaluate_js(f"document.querySelector({json.dumps(sel)}).open")
def frente(h):
    for z in (-1,-2): lib.u.SetWindowPos(lib.w.HWND(h),lib.w.HWND(z),0,0,0,0,3)
    time.sleep(.4)
def marcar(app,tela,acao,**opcoes):
    """Pede a marcação ao App, faz o gesto de verdade na janela de marcar e devolve o resultado. A janela-alvo fica acima de tudo (topmost),
    então a de marcar sobe acima dela para receber o gesto."""
    confere('o App aceita marcar',app.iniciar_marcacao(tela,**opcoes) is None)
    esperar(lambda:len(webview.windows)==3 and webview.windows[-1].evaluate_js("document.documentElement.hasAttribute('data-pronto')"))
    lib.u.SetWindowPos(lib.w.HWND(alca(webview.windows[-1])),lib.w.HWND(-1),0,0,0,0,3); time.sleep(.5)
    acao(); achado=[None]
    esperar(lambda:achado.__setitem__(0,app.marcacao()) or achado[0],8)
    esperar(lambda:len(webview.windows)==2,5); time.sleep(1); return achado[0] or {}
def abrir_editor(app,nome=None):
    app.abrir_editor(nome); esperar(lambda:len(webview.windows)==2,10); time.sleep(4); ed=webview.windows[-1]
    for z in (-1,-2): lib.u.SetWindowPos(lib.w.HWND(alca(ed)),lib.w.HWND(z),0,0,0,0,3)
    return ed
def teste():
    jan=webview.windows[0]; alvo=None; app=None
    try:
        jan.events.loaded.wait(20); time.sleep(2); app=ref[0]; disp=app._dispositivo; tela=list(disp.resolucao())
        arq=lib.SAIDA+'/alvo.txt'; alvo=lib.abrir_alvo(arq,'alvo_editor.py'); time.sleep(.5)
        pos=json.loads(Path(arq+'.json').read_text(encoding='utf8')); hal=lib.u.FindWindowW(None,'ALVO-TESTE')
        ed=abrir_editor(app)
        # as três marcações de verdade, com a janela-alvo à vista (ela fica acima de tudo)
        clique=marcar(app,tela,lambda:(cursor(*pos['caixa']),time.sleep(.4),mouse(2),mouse(4)))
        confere('marcou o ponto do clique',clique.get('ponto')==pos['caixa'],clique)
        cor=marcar(app,tela,lambda:(cursor(*pos['cor']),time.sleep(.4),mouse(2),mouse(4)),cor=True)
        confere('marcou a cor da faixa',cor.get('ponto')==pos['cor'] and (cor.get('cor') or '').upper()=='#1E9E50',cor)
        x,y,l,a=pos['area']; ref_=marcar(app,tela,lambda:arrastar((x,y),(x+l,y+a)),referencia=True)
        confere('marcou a área e tirou a referência',bool(ref_.get('referencia')) and ref_.get('area') and abs(ref_['area'][2]-l)<=3,ref_)
        # o fluxo: clique, três decisões, uma decisão que dá falso e um "Repetir até" de variável
        cx,cy=clique.get('ponto',pos['caixa']); px,py=cor.get('ponto',pos['cor']); ax,ay,al,aa=ref_.get('area',pos['area'])
        def decisao(c,sim,nao): return dict(tipo='decisao',juncao='e',condicoes=[dict(c,negar=False)],entao=[dict(tipo='texto',texto=sim)],senao=[dict(tipo='texto',texto=nao)])
        blocos=[dict(tipo='clique',botao='left',duplo=False,x=cx,y=cy),
                decisao(dict(tipo='cor',onde='ponto',x=px,y=py,cor=cor.get('cor','#1E9E50'),tolerancia=10),'C','c'),
                decisao(dict(tipo='texto',onde='tela',texto='4729'),'T','t'),
                decisao(dict(tipo='imagem',x=ax,y=ay,largura=al,altura=aa,referencia=ref_.get('referencia','0'*16+'.png'),semelhanca=90),'I','i'),
                decisao(dict(tipo='texto',onde='tela',texto='Pedido Cancelado 9999'),'X','n'),
                dict(tipo='repetir_ate',juncao='e',condicoes=[dict(tipo='variavel',negar=False,variavel='n',operador='>',valor=3)],limite=dict(voltas=10),
                     blocos=[dict(tipo='texto',texto='{n}'),dict(tipo='proximo',variavel='n')])]
        variaveis=[dict(nome='n',tipo='int',regra='progressivo',inicial=1,passo=1,limite=None)]
        ed.evaluate_js(f"estado.resolucao={json.dumps(tela)}; estado.variaveis={json.dumps(variaveis)}; for (const b of {json.dumps(blocos)}) adicionar(b); campoNome.value='editor-real'; 0")
        time.sleep(1); confere('o editor mostra os blocos',ed.evaluate_js("document.querySelectorAll('.cartao').length")>=6)
        # fechar com alterações: a pergunta; Cancelar fica, Salvar salva e fecha (a janela-alvo sai da frente para não cobrir o editor)
        lib.u.ShowWindow(hal,6); frente(alca(ed)); fechar_pelo_x(ed); esperar(lambda:aberto(ed,'#fechar-editor'),5)
        rotulos=ed.evaluate_js("[...document.querySelectorAll('#fechar-editor footer button')].map(b=>b.textContent.trim())")
        confere('o × com alterações pergunta Salvar / Descartar / Cancelar',aberto(ed,'#fechar-editor') and sorted(rotulos or [])==['Cancelar','Descartar','Salvar'],rotulos)
        clicar(ed,'#fechar-editor .cancelar',1)
        confere('Cancelar deixa o editor aberto e nada salvo',len(webview.windows)==2 and not aberto(ed,'#fechar-editor') and not (pasta/'fluxos'/'editor-real.json').exists())
        fechar_pelo_x(ed); esperar(lambda:aberto(ed,'#fechar-editor'),5); clicar(ed,'#fechar-editor .principal',.3)
        confere('Salvar salva e fecha o editor',esperar(lambda:len(webview.windows)==1 and (pasta/'fluxos'/'editor-real.json').exists(),10))
        d=json.loads((pasta/'fluxos'/'editor-real.json').read_text(encoding='utf8')) if (pasta/'fluxos'/'editor-real.json').exists() else {}
        confere('o arquivo tem os blocos, a variável e a resolução',[b['tipo'] for b in d.get('blocos',[])]==['clique']+['decisao']*4+['repetir_ate'] and d.get('variaveis')==variaveis and d.get('resolucao')==tela,d)
        confere('a referência foi para a pasta do fluxo',any((pasta/'fluxos').rglob(ref_.get('referencia') or '-')))
        # Descartar: muda o nome, fecha pelo × e escolhe Descartar
        ed=abrir_editor(app,'editor-real'); ed.evaluate_js("adicionar({tipo:'esperar',segundos:1}); 0"); time.sleep(.5)
        fechar_pelo_x(ed); esperar(lambda:aberto(ed,'#fechar-editor'),5); clicar(ed,'#fechar-editor .descartar-alteracoes',.3)
        confere('Descartar fecha sem salvar',esperar(lambda:len(webview.windows)==1,8) and json.loads((pasta/'fluxos'/'editor-real.json').read_text(encoding='utf8') if (pasta/'fluxos'/'editor-real.json').exists() else 'null')==d)
        # executar e conferir o que a janela-alvo recebeu
        lib.u.ShowWindow(hal,9); time.sleep(.8)
        app.selecionar_fluxo('editor-real'); app.executar()
        esperar(lambda:app._execucao,5); esperar(lambda:not app._execucao,40); time.sleep(.5)
        texto=lib.ler(arq)[0]
        confere('a execução seguiu cor, texto e imagem pelo ENTÃO, o texto ausente pelo SENÃO e o laço até n > 3',texto=='CTIn123',repr(texto))
        h=app.historico()[0]; linhas=app.linhas_da_execucao(h['id'])
        confere('terminou, com uma linha por decisão e a do laço',h['resultado']=='terminou' and len(linhas)==5,h['resultado'],[l['texto'] for l in linhas])
        alvo.kill(); alvo=None
        # um fluxo de outra resolução troca a tela de verdade e a restaura ao terminar
        outra=[1920,1080] if [1920,1080] in disp.modos() and tela!=[1920,1080] else next(m for m in disp.modos() if m!=tela)
        motivo=app.salvar_fluxo('outra-resolucao',[dict(tipo='decisao',juncao='e',condicoes=[dict(tipo='cor',negar=False,onde='ponto',x=10,y=10,cor='#000000',tolerancia=50)],
                                                     entao=[dict(tipo='esperar',segundos=2)],senao=[dict(tipo='esperar',segundos=2)])],resolucao=outra)
        confere('salvou o fluxo de outra resolução',motivo is None,motivo)
        app.selecionar_fluxo('outra-resolucao'); app.executar()
        confere('trocou a tela para a resolução do fluxo',esperar(lambda:disp.resolucao()==outra,10),disp.resolucao(),outra)
        confere('terminou e restaurou a resolução',esperar(lambda:not app._execucao,20) and esperar(lambda:disp.resolucao()==tela,8),disp.resolucao())
        abrir_editor(app,'editor-real')  # sem alterações: o Sair do fim fecha o editor e o app de uma vez (senão o teste não termina)
    except BaseException: traceback.print_exc(); confere('sem erro',False)
    finally:
        mouse(4)
        if alvo: alvo.kill()
        try:
            if app and app._execucao: app.executar()
        except Exception: pass
        print('FALHAS:',falhas,flush=True); lib.sair()
webview.start=lambda:(threading.Thread(target=teste,daemon=True).start(),start())
import runpy; runpy.run_module('clicker_bot',run_name='__main__',alter_sys=True)
