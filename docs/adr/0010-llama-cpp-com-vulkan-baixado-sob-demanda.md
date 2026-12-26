# Rodar os modelos com o llama.cpp e Vulkan, baixado só quando o usuário ativa

Os modelos de Transcrever e do bloco AI rodam no PC pelo `llama-server` do llama.cpp, no pacote Vulkan para Windows. O app vai para PCs de outras pessoas, com placas AMD, NVIDIA ou Intel, e o Vulkan atende as três sem instalar nada; sem placa compatível, o mesmo pacote usa o processador. O motor e os modelos são baixados pelo app, de endereços e versões fixos e conferidos por SHA-256, então o instalador continua pequeno.

## Considered Options

- Ollama: exige outro programa instalado, e a documentação da Unsloth diz que os arquivos do Qwen3.5 não funcionam nele.
- Pacote CUDA: pode ser mais rápido em NVIDIA, mas só serve para ela e obrigaria a manter dois motores.
- Biblioteca Python (llama-cpp-python): entra no instalador e depende de compilação para a versão do Python do app.

## Consequences

Saem várias versões do llama.cpp por dia: o app fica na que foi testada (b13714) e só muda com um teste. O servidor escuta só em 127.0.0.1, numa porta livre e com uma chave sorteada a cada início, porque sem ela qualquer página aberta no navegador poderia usá-lo. Só foi testado numa RX 6600.
