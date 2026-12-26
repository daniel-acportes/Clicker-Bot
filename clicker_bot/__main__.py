import ctypes
import json
import os
import subprocess
import sys
import time
import winreg
import winsound
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from pathlib import Path
from threading import Thread

import webview

import clicker_bot
from clicker_bot.app import App
from clicker_bot.regras import FILTRO
from clicker_bot.dispositivo import Dispositivo

PACOTE = Path(clicker_bot.__file__).parent
INSTALADO = getattr(sys, "frozen", False)
DADOS = Path(os.environ["LOCALAPPDATA"], "Clicker-Bot") if INSTALADO else PACOTE.parent
INICIO_COM_O_WINDOWS = r"Software\Microsoft\Windows\CurrentVersion\Run"
DESATIVADO_PELO_WINDOWS = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
SW_MINIMIZE, SW_SHOWMINNOACTIVE = 6, 7
WM_SYSCOMMAND, SC_RESTORE = 0x0112, 0xF120
ERROR_ALREADY_EXISTS = 183
EVENT_MODIFY_STATE = 0x0002
TITULO = "Clicker-Bot"
user32, kernel32 = ctypes.windll.user32, ctypes.WinDLL("kernel32", use_last_error=True)


def unica_copia():
    """Devolve o evento que pede para mostrar a janela. Se o app já está aberto, aciona-o e encerra esta cópia."""
    if "--sair" in sys.argv:  # o mesmo que o "Sair" do ícone na cópia aberta; sem cópia aberta, não faz nada
        evento = kernel32.OpenEventW(EVENT_MODIFY_STATE, False, TITULO + " sair")
        if evento:
            kernel32.SetEvent(evento)
        sys.exit()
    evento = kernel32.CreateEventW(None, False, False, TITULO)
    if evento and ctypes.get_last_error() != ERROR_ALREADY_EXISTS:
        return evento
    if evento:
        user32.AllowSetForegroundWindow(-1)  # sem isto o Windows não deixa a outra cópia vir para a frente
        kernel32.SetEvent(evento)
    else:  # a outra cópia é de administrador e não recebe o pedido
        user32.MessageBoxW(None, "O app já está aberto. Use o ícone perto do relógio.", TITULO, 0x40)
    sys.exit()


def cor_de_fundo(modo):
    """Cor da janela antes da primeira pintura, para não piscar no tema errado.
    Só o modo "sistema" depende do Windows."""
    if modo != "sistema":
        return "#ECECEC" if modo == "claro" else "#202020"
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        ) as chave:
            claro = winreg.QueryValueEx(chave, "AppsUseLightTheme")[0]
    except OSError:
        claro = False
    return "#ECECEC" if claro else "#202020"


def inicia_com_o_windows():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, INICIO_COM_O_WINDOWS) as chave:
            winreg.QueryValueEx(chave, TITULO)
    except OSError:
        return False
    # o Gerenciador de Tarefas desativa sem apagar o valor: grava 03 (ativado é 02) no primeiro byte deste
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, DESATIVADO_PELO_WINDOWS) as aprovados:
            return not winreg.QueryValueEx(aprovados, TITULO)[0][0] & 1
    except OSError:  # sem a chave ou o valor, o Windows não o desativou
        return True


def trocar_inicio_com_o_windows(item, _):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, INICIO_COM_O_WINDOWS, 0, winreg.KEY_SET_VALUE) as chave:
        if item.Checked:
            with suppress(FileNotFoundError):  # pode ter sido apagado por fora com o menu aberto
                winreg.DeleteValue(chave, TITULO)
        else:  # o mesmo valor que o instalador.iss grava
            winreg.SetValueEx(chave, TITULO, 0, winreg.REG_SZ, f'"{sys.executable}" --escondido')
    if not item.Checked:  # sem apagar o "desativado" do Gerenciador de Tarefas, o app seguiria sem abrir
        with suppress(FileNotFoundError), winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, DESATIVADO_PELO_WINDOWS, 0, winreg.KEY_SET_VALUE
        ) as aprovados:
            winreg.DeleteValue(aprovados, TITULO)
    item.Checked = inicia_com_o_windows()


def bipe(frequencia):
    with suppress(RuntimeError):  # sem saída de som, o app continua
        winsound.Beep(frequencia, 120)


def alca(j=None):
    return (j or janela).native.Handle.ToInt32()


def abrir(j=None):
    """Traz a janela (a principal, sem j) para a frente, esteja ela escondida ou minimizada."""
    j = j or janela
    if not user32.IsWindowVisible(alca(j)):
        j.show()
        if j is janela:
            app.janela_voltou()  # sair de escondida não dispara o evento de restaurar
    if user32.IsIconic(alca(j)):  # em uma janela maximizada, restaurar a diminuiria
        # Restaurar com ShowWindow a partir desta thread deixa o WebView2 em branco e sem cliques.
        user32.SendMessageW(alca(j), WM_SYSCOMMAND, SC_RESTORE, 0)
    user32.SetForegroundWindow(alca(j))


def mostrar(evento, dados):
    escondida = not user32.IsWindowVisible(alca())
    if evento in ("atalho", "atualizacao", "tema", "fluxos", "modelos", "abrir_ia"):  # só a página precisa saber: sem som e sem mexer na janela
        pass
    elif evento == "inicio":
        if not escondida:
            # O minimizar comum ativa outra janela mesmo quando o app não está na frente.
            na_frente = user32.GetForegroundWindow() == alca()
            user32.ShowWindow(alca(), SW_MINIMIZE if na_frente else SW_SHOWMINNOACTIVE)
        bipe(880)
        if dados:  # a tela vai mudar de resolução ou a escala é outra: a janela já saiu da frente
            notificar(dados["aviso"])
    elif evento == "notificacao":  # um aviso ou um cancelamento de agendamento: a página só sabe se o usuário clicar
        notificar(dados["texto"], dados if "agendamento" in dados else None)
        return
    else:
        if evento == "fim":
            bipe(587)
        aviso = dados if evento == "aviso" else dados.get("aviso")
        if isinstance(dados, dict) and dados.get("agendado"):  # a janela não volta ao fim de uma execução agendada
            if aviso:
                notificar(aviso)
        elif not escondida or not aviso and dados:  # há uma gravação para nomear ou substituir
            abrir()
        elif aviso:
            notificar(aviso)
    chamada = f"aoNotificar({json.dumps(evento)}, {json.dumps(dados)})"
    janela.run_js(chamada)
    if evento == "tema" and editor:  # o editor segue o tema e a cor de destaque
        editor.run_js(chamada)


def criar_icone():
    """Ícone perto do relógio e o × da janela. Roda na thread da janela, que é quem recebe os cliques."""
    global icone
    from System.Windows.Forms import ContextMenuStrip, MouseButtons, NotifyIcon  # só existe depois do webview.start

    icone = NotifyIcon()
    icone.Icon, icone.Text = janela.native.Icon, TITULO
    menu = icone.ContextMenuStrip = ContextMenuStrip()
    menu.Items.Add("Abrir").Click += lambda *_: fila.submit(abrir)
    if INSTALADO:
        item = menu.Items.Add("Iniciar com o Windows")
        item.Checked = inicia_com_o_windows()
        item.Click += trocar_inicio_com_o_windows
    menu.Items.Add("Sair").Click += lambda *_: Thread(target=sair).start()
    icone.MouseClick += lambda _, e: e.Button == MouseButtons.Left and fila.submit(abrir)
    icone.BalloonTipClicked += lambda *_: fila.submit(ao_clicar_no_balao)
    icone.Visible = True
    janela.native.FormClosing += ao_fechar
    Thread(target=conferir_agendamentos, daemon=True).start()  # só aqui o aviso de um arquivo danificado tem como aparecer


def ao_clicar_no_balao():
    """Abre a janela e, se o balão era o aviso de um agendamento, leva a página ao "Não rodar desta vez"."""
    abrir()
    aviso = balao_de_agendamento
    agendamento = aviso and next((a for a in app.agendamentos() if a["id"] == aviso["agendamento"]), None)
    if agendamento:
        dados = {"id": agendamento["id"], "ocorrencia": aviso["ocorrencia"], "nome": agendamento["nome"], "hora": agendamento["hora"]}
        janela.run_js(f"aoNotificar('agendamento', {json.dumps(dados)})")


def notificar(texto, agendamento=None):
    """`agendamento`: {"agendamento", "ocorrencia"} se o balão é o aviso de um agendamento."""
    global balao_de_agendamento
    from System import Action
    from System.Windows.Forms import ToolTipIcon

    balao_de_agendamento = agendamento  # o clique vale para o último balão mostrado
    janela.native.BeginInvoke(Action(lambda: icone.ShowBalloonTip(10000, TITULO, texto, ToolTipIcon.Warning)))


def ao_fechar(_, evento):
    """O × só esconde a janela; quem fecha o app é o "Sair", o Windows ao desligar ou o instalador."""
    global saindo
    from System.Windows.Forms import CloseReason

    if saindo:
        return
    if evento.CloseReason == CloseReason.UserClosing:
        evento.Cancel = True
        janela.hide()
    elif app.fechar():
        saindo = True
        icone.Dispose()
        app.fechar_editor()
    else:
        evento.Cancel = True


def gerir_editor(acao):
    """O pedido do App à janela do editor. Fica fina: o que decide (um só aberto, o fluxo em edição) é do App."""
    global editor
    if acao == "abrir":
        editor = webview.create_window(
            "Editor de fluxos",
            str(PACOTE / "ui" / "editor.html"),
            js_api=app,
            maximized=True,
            background_color=cor_de_fundo(app.tema()["modo"]),
        )
        editor.events.closing += ao_fechar_editor
        editor.events.closed += ao_fechado_editor
    elif acao == "esconder" and editor:  # para marcar na tela: o print não pode pegar o editor
        editor.hide()
        time.sleep(0.4)  # a janela precisa ter saído da tela quando o App tirar o print
    elif acao in ("trazer", "mostrar") and editor:
        abrir(editor)
    elif acao == "fechar" and editor:
        with suppress(Exception):  # a janela pode já ter sido fechada pelo Windows
            editor.destroy()


def gerir_principal(acao):
    """O pedido do App à janela principal sair da frente do print, quando o ajuste rápido marca na tela, e voltar ou vir para a frente."""
    if acao == "esconder":
        janela.hide()
        time.sleep(0.4)  # a janela precisa ter saído da tela quando o App tirar o print
    elif acao == "mostrar":
        abrir()


def gerir_marcador(acao):
    """O pedido do App à janela de marcar na tela: o print em tela cheia, por cima de tudo. Fica fina: o que decide é do App."""
    global marcador
    if acao == "abrir":
        marcador = webview.create_window(
            "Marcar na tela",
            str(PACOTE / "ui" / "marcar.html"),
            js_api=app,
            fullscreen=True,
            on_top=True,
            background_color=cor_de_fundo(app.tema()["modo"]),
        )
        marcador.events.closed += ao_fechado_marcador
        user32.SetForegroundWindow(alca(marcador))  # o Esc só chega com a janela em foco
    elif acao == "fechar" and marcador:
        janela_de_marcar, marcador = marcador, None
        # o destroy espera pela janela, que pode estar numa chamada à ponte: de outra thread
        Thread(target=destruir, args=(janela_de_marcar,), daemon=True).start()


def destruir(janela_aberta):
    with suppress(Exception):  # o Windows pode já a ter fechado
        janela_aberta.destroy()


def ao_fechado_marcador():
    """Fechada por fora (Alt+F4, o Windows): vale como cancelar."""
    global marcador
    marcador = None
    app.cancelar_marcacao()


def ao_fechar_editor(window):
    """O × do editor: a página decide se pergunta sobre as alterações e, quando for o caso, pede o fechamento ao App."""
    if app.editor_aberto() and not saindo:
        # o closing roda na thread da janela e o run_js espera por ela: chamado daqui, trava
        Thread(target=window.run_js, args=("pedirFechar()",), daemon=True).start()
        return False


def ao_fechado_editor():
    global editor
    editor = None
    app.fechar_editor()


def sair():
    global saindo, instalador
    app.cancelar_marcacao()  # o print em tela cheia não pode ficar na frente de quem quer sair
    if app.editor_aberto() and editor:
        if editor.evaluate_js("sujo()"):  # alterações não salvas: o editor pergunta antes, e quem quer sair pede de novo
            gerir_editor("trazer")
            editor.run_js("pedirFechar()")
            instalador = None  # senão o próximo Sair instalaria sem ninguém pedir
            return False
        app.fechar_editor()
    if app.fechar():
        saindo = True
        icone.Dispose()  # sem isto o ícone fica lá até o mouse passar por cima
        janela.destroy()
        return True
    instalador = None
    fila.submit(abrir)
    return False


def instalar(arquivo):
    global instalador
    instalador = arquivo
    return sair()


def escolher_arquivo(modo, sugestao):
    """A janela de salvar ou abrir do Windows; devolve o caminho ou None se o usuário cancelou."""
    salvar = modo == "salvar"
    escolhido = webview.windows[0].create_file_dialog(
        webview.SAVE_DIALOG if salvar else webview.OPEN_DIALOG,
        save_filename=sugestao,
        file_types=(FILTRO,),
    )
    if isinstance(escolhido, (list, tuple)):
        escolhido = escolhido[0] if escolhido else None
    return escolhido or None


def procurar_atualizacoes():
    while True:
        app.procurar_atualizacao()
        time.sleep(24 * 60 * 60)


def conferir_agendamentos():
    while not saindo:
        with suppress(Exception):  # uma exceção não pode matar a thread
            app.conferir_agendamentos()
        time.sleep(1)


def ouvir_outras_copias():
    while kernel32.WaitForSingleObject(pedido_de_abrir, -1) == 0 and not saindo:
        fila.submit(abrir)
    kernel32.CloseHandle(pedido_de_abrir)  # daqui em diante, abrir o app abre uma cópia nova


def ouvir_pedido_de_sair():
    while kernel32.WaitForSingleObject(pedido_de_sair, -1) == 0 and not saindo:
        sair()


def mostrar_com_tema():
    """O WebView2 pinta um fundo próprio antes da página: a janela só aparece depois do tema."""
    limite = time.monotonic() + 3
    while time.monotonic() < limite and not janela.evaluate_js("!!document.documentElement.dataset.theme"):
        time.sleep(0.02)
    time.sleep(0.1)  # tempo de a página pintar
    janela.show()


pedido_de_abrir = unica_copia()
pedido_de_sair = kernel32.CreateEventW(None, False, False, TITULO + " sair")
saindo, icone, instalador, balao_de_agendamento, editor, marcador = False, None, None, None, None, None
DADOS.mkdir(exist_ok=True)
fila = ThreadPoolExecutor(1)
app = App(Dispositivo(), DADOS, lambda evento, dados=None: fila.submit(mostrar, evento, dados), instalar, arquivo=escolher_arquivo, editor=gerir_editor, marcador=gerir_marcador, janela=gerir_principal)
janela = webview.create_window(
    TITULO,
    str(PACOTE / "ui" / "index.html"),
    js_api=app,
    width=1000,
    height=720,
    background_color=cor_de_fundo(app.tema()["modo"]),
    hidden=True,
)
if "--escondido" not in sys.argv:
    janela.events.loaded += mostrar_com_tema
janela.events.before_show += criar_icone
janela.events.restored += app.janela_voltou
janela.events.maximized += app.janela_voltou
ouvinte = Thread(target=ouvir_outras_copias, daemon=True)
ouvinte.start()
Thread(target=ouvir_pedido_de_sair, daemon=True).start()
if INSTALADO:
    Thread(target=procurar_atualizacoes, daemon=True).start()
webview.start()
saindo = True
kernel32.SetEvent(pedido_de_abrir)
ouvinte.join()
if instalador:
    # sem a variável, o app reaberto pelo instalador acharia que é parte desta cópia
    ambiente = os.environ | {"PYINSTALLER_RESET_ENVIRONMENT": "1"}
    subprocess.Popen([instalador, "/VERYSILENT", "/SUPPRESSMSGBOXES"], env=ambiente)
