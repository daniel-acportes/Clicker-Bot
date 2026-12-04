# Aplicativo em .exe com instalador

O app também vai para PCs sem Python, então é empacotado com PyInstaller e instalado com Inno Setup, que cria os atalhos e troca os arquivos na atualização. Instalar por `git` foi descartado porque exigiria Git e Python em cada PC. O risco aceito é um antivírus acusar o .exe por engano, porque ele não é assinado e lê o teclado.
