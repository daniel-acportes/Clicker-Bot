"""O bloco AI da v5.1 com o motor e os modelos de verdade, os da pasta modelos/. Não abre janela nem mexe no mouse: dá para rodar com o PC em uso.
`v51_modelos.py [--baixar] [modelo...]`: sem modelo, roda os que já foram baixados; com `--baixar`, baixa antes os pedidos, como o app faria.
- as imagens de TESTE-PARA-AI-OCR/ (fora do git) passam pelo transcritor e pela Múltipla escolha;
- Texto em cálculo, "Que tela é esta?" e Livre leem textos fixos, e o Livre pede uma sugestão;
- nenhum llama-server sobra no fim.
Mostra o acerto. Só conta como falha um defeito: uma resposta errada ou em dúvida não é."""
import re, subprocess, sys, time
from pathlib import Path
from threading import Event
RAIZ = Path(__file__).parent.parent; sys.path.insert(0, str(RAIZ)); sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from clicker_bot import modelos
from clicker_bot.modelos import Modelos
from clicker_bot.motor import Motor
from clicker_bot.sugestao_da_ai import sugerir
from clicker_bot.teste_da_ai import testar
from clicker_bot.transcricao import PERGUNTA, sem_latex

CERTAS = {'1': 'A climbing rope', '2': 'A volcano science kit', '3': 'Stilts', '4': 'A snorkel set', '5': 'A compass', '6': 'A jump rope', '7': 'Plain sneakers', '8': 'Osso de Brinquedo', '9': '10', '10': 'MEIGA',
          '11': '12', '12': 'Pedro Álvares Cabral', '13': 'Pedro Álvares Cabral', '14': 'em que', '15': None, '16': 'II e III'}  # None: a questão não dá para responder
RECIBO = 'PADARIA ESTRELA DO SUL LTDA\n12/11/2026 08:42:10\n2 x PAO FRANCES 1,50 3,00\n1 x CAFE COADO 6,90\nSUBTOTAL 9,90\nDESCONTO 0,90\nTOTAL R$ 9,00\nDINHEIRO 20,00\nTROCO 11,00'
def contexto(modo):
    """O contexto que o painel põe no bloco."""
    return (RAIZ / 'clicker_bot/ui/editor_ai.js').read_text(encoding='utf-8').split(f'  {modo}: {{')[1].split('contexto: `')[1].split('`')[0]
def v(nome, tipo='string'): return {'nome': nome, 'tipo': tipo, 'regra': 'fixo', 'valor': '' if tipo == 'string' else 'hoje' if tipo == 'date' else 0}
VARIAVEIS = [v('lido'), v('t'), v('n', 'double'), v('d', 'date')]
def bloco(modo, *resposta, **campos):
    return {'tipo': 'ai', 'modo': modo, 'ler': 'lido', 'contexto': campos.pop('contexto', None) or contexto(modo), 'resposta': list(resposta), 'prazo': 900, 'raciocinio': False,
            'conferir': True, 'na_duvida': 'duvida', 'abreviacoes': modo == 'calculo', 'respondeu': [], 'duvida': []} | campos
ESCOLHA = bloco('escolha', {'variavel': 't', 'recebe': 'texto'}, opcoes=None)
CONTA = bloco('calculo', {'variavel': 't'})
TELA = bloco('tela', {'variavel': 't', 'descricao': 'que tela é esta', 'valores': ['questão', 'pede valor', 'terminou', 'outra']})
LIVRE = bloco('livre', {'variavel': 't', 'descricao': 'o nome da loja'}, {'variavel': 'n', 'descricao': 'o valor pago'}, {'variavel': 'd', 'descricao': 'a data da compra'},
              contexto='O texto é um recibo de compra. Ache a loja, o valor pago, já com o desconto, e a data.')
CASOS = [('conta 1.33M', CONTA, 'Right gift: +1.33M Cheer. A wrong gift still pays a quarter. How much does a wrong gift pay?', '1330000/4'),
         ('conta das camisetas', CONTA, 'Um comerciante comprou 48 camisetas por R$ 1.152,00 e quer lucrar 25% sobre o custo de cada uma. Por quanto deve vender cada camiseta?', '1152/48*1.25'),
         ('conta sem dados', CONTA, 'João comprou 3 cadernos e uma caneta. Quanto ele gastou?', None),
         ('tela do fim', TELA, 'Prova enviada!\nVocê acertou 8 de 10.\nObrigado por participar.', 'terminou'), ('tela de valor', TELA, 'Digite o valor do pagamento:\nR$ ____\nContinuar', 'pede valor'),
         ('recibo', LIVRE, RECIBO, 'PADARIA ESTRELA DO SUL LTDA|9,00|12/11/26'), ('recibo sem os dados', LIVRE, 'Obrigado pela preferência! Volte sempre.', None)]

def motores():
    saida = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq llama-server.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True, errors='replace').stdout
    return {linha.split('","')[1]: int(re.sub(r'\D', '', linha.split('","')[4])) // 1024 for linha in saida.splitlines() if linha.startswith('"llama')}
ANTES = motores()  # os de outro programa não contam
da_loja = Modelos(RAIZ / 'modelos'); motor = Motor([da_loja.motor / 'llama-server.exe']); falhas = 0
def falhou(o_que, erro):
    global falhas; falhas += 1; print('FALHA', o_que, repr(erro), flush=True)

def igual(modo, veio, certo):
    if modo != 'calculo': return veio == certo
    from clicker_bot.calculo_da_ai import resultado
    return resultado(veio) == resultado(certo)

def perguntar(em_uso, nome, b, texto, certo, placar):
    inicio = time.time()
    try: r = testar(motor, None, em_uso, b, VARIAVEIS, texto, None, Event())
    except Exception as erro: return falhou(nome, erro)
    veio = '|'.join(valor for _, valor in next((x['valores'] for x in r['respostas'] if not x['problema']), [])) if r['ramo'] == 'respondeu' else None
    como = 'certa' if veio is not None and certo is not None and igual(b['modo'], veio, certo) else 'ERRADA' if veio is not None else 'dúvida certa' if certo is None else 'dúvida'
    placar[como] = placar.get(como, 0) + 1
    print(f'  {nome}: {como} ({time.time() - inicio:.0f} s) {veio if veio is not None else r["porque"][:110]}', flush=True)

def ler_imagens():
    textos = {}
    for n in CERTAS:
        arquivo = RAIZ / 'TESTE-PARA-AI-OCR' / f'Imagem{n}.png'
        if arquivo.is_file():
            try: textos[n] = sem_latex(motor.perguntar(da_loja.arquivos(modelos.TRANSCRITOR), PERGUNTA, arquivo.read_bytes(), 900, Event())[0]).strip()
            except Exception as erro: falhou(f'imagem {n}', erro)
    print(f'{len(textos)} imagens lidas', flush=True); return textos

pedidos = [a for a in sys.argv[1:] if a != '--baixar'] or [m for m in modelos.MODELOS if da_loja.pronto(m)]
if '--baixar' in sys.argv:
    for m in (m for m in pedidos if not da_loja.pronto(m)):
        inicio = time.time(); print('baixando', m, da_loja.baixar(m) or '', flush=True)
        while da_loja.estado(m)['estado'] == 'baixando': time.sleep(5)
        print(f'  {time.time() - inicio:.0f} s', flush=True)
        if not da_loja.pronto(m): falhou('baixar ' + m, da_loja.estado(m))
textos = ler_imagens()
for m in (m for m in pedidos if da_loja.pronto(m)):
    em_uso, placares, pico = (da_loja.arquivos(m), {pensa: modelos.raciocinio(m, modelos.MODELOS[m]['raciocinio'][0] if pensa else None) for pensa in (False, True)}), {}, 0
    print(f'== {m}', flush=True)
    for n, texto in textos.items(): perguntar(em_uso, f'imagem {n}', ESCOLHA, texto, CERTAS[n], placares.setdefault('imagens', {}))
    for nome, b, texto, certo in CASOS: perguntar(em_uso, nome, b, texto, certo, placares.setdefault('outros modos', {}))
    pico = max((mb for pid, mb in motores().items() if pid not in ANTES), default=0)
    try: s = sugerir(motor, em_uso, 'quero saber a loja, a data e quanto paguei neste recibo', [], 'lido', Event()); print('  sugestão:', [(x['nome'], x['tipo']) for x in s['novas']], s['contexto'][:120])
    except Exception as erro: falhou('sugestão', erro)
    print(f'  {placares}; memória do motor: {pico} MB', flush=True)
motor.fechar(); fim = time.time() + 15  # fechar não espera o Windows terminar
while (sobraram := motores().keys() - ANTES.keys()) and time.time() < fim: time.sleep(.5)
if sobraram: falhou('sobrou um motor', sobraram)
print('FALHAS:', falhas, flush=True)
