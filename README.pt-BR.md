# nautilus-notas

Notas tipo post-it em arquivos e pastas, no gerenciador de arquivos do GNOME (Nautilus).

*[Read in English](README.md)*

Escreva uma nota curta em qualquer arquivo ou pasta, como "desatualizado, falta atualizar" ou "esperando a versão assinada", e veja a nota ali mesmo, no gerenciador de arquivos.

![Uma pasta no modo de lista: a faixa com a nota da pasta no alto e notas coloridas embaixo dos nomes dos arquivos](screenshots/pasta-pt.png)

![A janelinha da nota, com a caixa de texto e as seis cores](screenshots/nota-pt.png)

## O que faz

- **Notas nos itens:** clique com o botão direito num arquivo ou pasta e escolha **Adicionar nota…**. O texto aparece embaixo do nome do item, na grade de ícones e na lista.
- **Notas na pasta aberta:** clique com o botão direito num espaço vazio e escolha **Adicionar nota à pasta…**. A nota aparece numa faixa no alto da pasta.
- **Seis cores:** amarelo, laranja, rosa, roxo, azul e verde.
- **Todas as notas:** uma janela com todas as notas da Pasta pessoal e dos discos externos conectados, com filtro por cor e caixa de busca. Clicar numa nota abre a pasta com o arquivo selecionado.
- **Coluna "Nota":** disponível no modo de lista, para ordenar pelas notas.
- **Teclado:** Enter salva, Shift+Enter quebra a linha, Esc cancela.
- **Idioma:** português quando o sistema está em português, inglês nos outros casos.

## Requisitos

- Gerenciador de arquivos do GNOME (Nautilus) com o **nautilus-python**:
  - Debian/Ubuntu: `sudo apt install python3-nautilus`
  - Fedora: `sudo dnf install nautilus-python`
  - Arch: `sudo pacman -S python-nautilus`
- GTK 4.12 e libadwaita 1.5 ou mais novos (GNOME 46 ou mais novo).

**Testado numa única configuração:** Ubuntu 26.10 com Nautilus 51, nautilus-python 4.1, GTK 4.24 e libadwaita 1.10. Não foi experimentado em nenhuma outra versão ou distribuição.

## Instalação

```sh
git clone https://github.com/gustavo-da-ursal/nautilus-notas.git
cd nautilus-notas
sh install.sh
nautilus -q
```

O `install.sh` copia os arquivos para a sua própria pasta de usuário e não pede senha de administrador. O `nautilus -q` fecha o gerenciador de arquivos, para que ele carregue a extensão na próxima vez que abrir.

Para instalar à mão, copie `notas.py` para `~/.local/share/nautilus-python/extensions/` e os arquivos de `icons/` para `~/.local/share/icons/hicolor/scalable/emblems/`.

## Desinstalação

```sh
sh uninstall.sh
nautilus -q
```

As notas continuam guardadas nos arquivos e voltam a aparecer se você reinstalar.

## Como as notas são guardadas

Não há banco de dados. Cada nota fica no próprio arquivo ou pasta, no atributo estendido `user.xdg.comment` (o atributo comum do freedesktop.org para comentários). A cor vai em `user.nautilus-notas.cor`. Em discos que não aceitam atributos estendidos, a nota vai para os metadados do GVfs.

O que decorre disso:

- **O arquivo não é alterado.** O conteúdo e a data de modificação continuam os mesmos.
- **Renomear e mover mantêm a nota,** desde que o item continue no mesmo disco.
- **Cópias costumam perder a nota.** Um `cp` simples, um arquivo zip, o envio para a nuvem ou um anexo de e-mail não levam atributos estendidos. O copiar e colar do próprio gerenciador não foi testado.
- **Limite de tamanho:** cerca de 3.000 letras por nota.

## Limites conhecidos

- **A faixa e o texto embaixo dos nomes dependem de partes internas do Nautilus.** O Nautilus não oferece a extensões um caminho público para desenhar ali, então a extensão encontra os elementos certos pelos nomes internos deles. Uma versão futura do Nautilus pode mudar esses nomes, e essas duas partes deixariam de aparecer até a extensão ser atualizada. Os itens de menu e a coluna usam a interface pública de extensões.
- **"Todas as notas" procura só na Pasta pessoal e nos discos externos** (`/media/<usuário>` e `/run/media/<usuário>`) e não entra em pastas ocultas.
- **A busca normal do gerenciador não enxerga as notas.** Use a caixa de busca de "Todas as notas".

## Créditos

A ideia, os requisitos e os testes são de Gustavo ([gustavo-da-ursal](https://github.com/gustavo-da-ursal)). Todo o código foi escrito pelo Claude, modelo de IA da Anthropic, ao longo de uma conversa com ele. O trabalho de montar o pacote e publicá-lo no GitHub também foi do Claude: Gustavo não sabe mexer no GitHub, mas acompanhou e supervisionou tudo.

Nenhuma pessoa revisou o código linha por linha. É um único arquivo Python de umas 600 linhas; leia antes de confiar algo importante a ele.

## Licença

[GPL-3.0-or-later](LICENSE).
