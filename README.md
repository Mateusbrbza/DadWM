# dadwm

Um ambiente de trabalho completo para X11, construído em volta de um gerenciador de janelas: barra, menu lateral, notificações, monitor do sistema, Bluetooth e tela de bloqueio, todos com o mesmo visual e usáveis pelo teclado.

![Área de trabalho com a barra e o papel de parede](screenshots/desktop.png)

É o meu fork do [chadwm](https://github.com/siduck/chadwm), que por sua vez é um [dwm](https://dwm.suckless.org/) 6.5 com patches. É um projeto pessoal, feito para a minha máquina (Ubuntu 24.04, CPU e GPU AMD, teclado us/br). Pode servir de base para o seu, mas espere ter que adaptar algumas coisas: veja [O que é específico da minha máquina](#o-que-é-específico-da-minha-máquina).

O binário, as pastas e os scripts continuam se chamando `chadwm`.

**Nesta página:** [Funcionalidades](#funcionalidades) · [O que ele usa](#o-que-ele-usa) · [Instalação](#instalação) · [Atalhos](#atalhos) · [Personalização](#personalização) · [Créditos](#créditos)

## Funcionalidades

### Janelas e barra

- Seis workspaces, cada um com o ícone e a cor do seu uso: navegador, terminal, Docker, código, Discord e Obsidian.
- Dois layouts: lado a lado (tile) e uma janela por vez com abas (monocle). O ícone na barra alterna entre eles.
- Cantos arredondados em todas as janelas e borda azul na que está em foco.
- A barra mostra a janela atual, as notificações guardadas, a carga da CPU, a memória, a hora e os ícones dos aplicativos em segundo plano.
- Os painéis abrem na frente de tudo, em qualquer workspace, e fecham ao clicar fora.

### Menu lateral

<img src="screenshots/menu.png" alt="Menu lateral com clima, volume, Pomodoro e uso do sistema" width="300" align="right">

Abre com `Super` **duas vezes** ou pelo primeiro botão da barra.

- **Clima** da cidade escolhida: temperatura, como está o dia, chance de chuva, vento, mínima e máxima.
- **Volume** do som e do microfone.
- **Pomodoro** de 1 a 60 minutos, que continua contando com o menu fechado e segura as notificações enquanto roda.
- **Uso do sistema:** disco, CPU, memória, temperatura e tempo ligado.
- **Botões**, em ordem: silenciar notificações, monitor do sistema, Bluetooth e menu de energia.

<br clear="right">

### Central de notificações

![Lista de notificações aberta ao lado da área de trabalho](screenshots/notifications.png)

Um serviço próprio, no lugar do dunst. Os popups somem sozinhos, mas ficam guardados na lista, que abre ao clicar no contador da barra. Clicar em uma notificação leva até a janela do aplicativo, mesmo em outro workspace.

Com o Pomodoro rodando ou com as notificações silenciadas no sino do menu, nada aparece na tela: elas vão direto para a lista e um aviso no fim diz quantas chegaram. A lista guarda até 100 e se perde ao sair da sessão.

<details>
<summary>Controles das notificações</summary>

| Ação | O que faz |
|---|---|
| Botão esquerdo, no popup ou na lista | Ir para a janela do aplicativo |
| Botão direito, no popup ou na lista | Apagar a notificação |
| `Clear all` | Apagar todas |
| `q`, `Esc`, clicar fora ou de novo na barra | Fechar a lista |

</details>

### Monitor do sistema

![Monitor do sistema na aba Resources](screenshots/system-monitor.png)

Abre com `Super + T`. Tem uma aba com os processos, com busca e ordenação, e outra com gráficos de CPU, memória, rede e disco. É somente para visualização e se navega como no vim.

<details>
<summary>Teclas do monitor do sistema</summary>

| Tecla | Ação |
|---|---|
| `j` / `k` | Mover na lista |
| `h` / `l` | Trocar a coluna de ordenação |
| `Tab` | Alternar entre Processes e Resources |
| `g` / `G` | Início / fim |
| `Ctrl + D` / `Ctrl + U` | Meia página para baixo / cima |
| `/` | Buscar por nome ou PID |
| `q` ou `Esc` | Fechar (clicar fora também fecha) |

</details>

### Bluetooth

![Painel de Bluetooth com um fone pareado](screenshots/bluetooth.png)

Abre com `Super + Shift + B`. A aba Devices mostra os dispositivos pareados, com a bateria quando o aparelho informa; a Nearby procura novos.

<details>
<summary>Teclas do Bluetooth</summary>

| Tecla | Ação |
|---|---|
| `j` / `k` | Mover na lista |
| `Enter` | Conectar / desconectar; na aba Nearby, parear |
| `Tab` | Alternar entre Devices e Nearby |
| `x` | Esquecer o dispositivo (pede confirmação) |
| `p` | Ligar / desligar o Bluetooth |
| `q` ou `Esc` | Fechar |

</details>

### Aplicativos e menu de energia

| `Super + Space` | `Super + Backspace` |
|:---:|:---:|
| <img src="screenshots/launcher.png" alt="Lançador de aplicativos" width="480"> | <img src="screenshots/power-menu.png" alt="Menu de energia" width="280"> |

### Tela de bloqueio

![Papel de parede desfocado com um campo de senha no centro](screenshots/lock-screen.png)

O papel de parede atual desfocado e só um campo de senha, no estilo do hyprlock. Quem bloqueia de fato é o xsecurelock. Fica no menu de energia, em *Lock screen*.

### Recompilar sem sair da sessão

`recompile-wm` compila, instala e reinicia o gerenciador com as janelas abertas. Se a compilação falhar, nada é instalado.

## O que ele usa

| Parte | Feita com |
|---|---|
| Gerenciador de janelas e barra | C, Xlib e Xft, sobre o [dwm](https://dwm.suckless.org/) 6.5 / [chadwm](https://github.com/siduck/chadwm); Imlib2 para os ícones das janelas |
| Textos da barra | shell (`scripts/bar.sh`) |
| Menu lateral | [eww](https://github.com/elkowar/eww) |
| Notificações | Python com GTK 3 e D-Bus |
| Monitor do sistema | Python com curses e psutil, em uma janela do [Alacritty](https://alacritty.org) |
| Bluetooth | Python com curses e [BlueZ](https://github.com/bluez/bluez), pelo D-Bus |
| Aplicativos, energia e lista de atalhos | [rofi](https://github.com/davatorium/rofi) |
| Tela de bloqueio | [xsecurelock](https://github.com/google/xsecurelock), com o campo de senha em Python e o fundo pelo ImageMagick |
| Composição e cantos arredondados | [picom](https://github.com/yshui/picom) |
| Clima | [Open-Meteo](https://open-meteo.com), sem cadastro nem chave |
| Capturas de tela e papel de parede | [flameshot](https://flameshot.org) e [feh](https://feh.finalrewind.org) |
| Tema e fonte | tundra e [JetBrainsMono Nerd Font](https://www.nerdfonts.com) |

## Instalação

Os comandos abaixo são para Ubuntu/Debian.

### 1. Dependências

```sh
# compilação
sudo apt install build-essential libx11-dev libxft-dev libxi-dev libxinerama-dev \
  libxrender-dev libfontconfig-dev libimlib2-dev

# uso
sudo apt install dash alacritty rofi picom feh flameshot bluez lm-sensors \
  python3-psutil pulseaudio-utils libnotify-bin libglib2.0-bin x11-xserver-utils x11-xkb-utils \
  psmisc curl xsecurelock imagemagick x11-utils \
  python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0
```

Também são necessários, fora do apt:

- **[eww](https://elkowar.github.io/eww/)** 0.6.0, para o menu lateral (precisa estar no `PATH`)
- **[JetBrainsMono Nerd Font](https://www.nerdfonts.com/font-downloads)**, para os textos e ícones

Opcionais: `slock` (bloqueia a tela quando o Pomodoro termina) e `dunst` (assume as notificações se o serviço próprio não puder rodar).

### 2. Baixar

A pasta precisa ser `~/.config/chadwm`:

```sh
git clone https://github.com/Mateusbrbza/dadwm.git ~/.config/chadwm
cd ~/.config/chadwm
```

### 3. Ajustar o usuário

Alguns arquivos têm o caminho `/home/mateusbrbza` fixo. Troque pelo seu:

```sh
sed -i "s#/home/mateusbrbza#$HOME#g" chadwm/config.def.h scripts/powermenu.sh eww/src/footer.yuck
```

### 4. Copiar as configurações do eww e do rofi

Eles são carregados de `~/.config/eww` e `~/.config/rofi`, não da pasta do repositório. Se você já tem essas pastas, faça um backup antes.

```sh
cp -r eww ~/.config/eww
mkdir -p ~/.config/rofi && cp rofi/config.rasi ~/.config/rofi/
```

Instale também a fonte com o ícone do Obsidian, usado no sexto workspace:

```sh
mkdir -p ~/.local/share/fonts && cp fonts/dadwm-icons.ttf ~/.local/share/fonts/ && fc-cache
```

### 5. Compilar e instalar

```sh
cd chadwm
sudo make install
```

### 6. Criar o alias

No `~/.bashrc` ou `~/.zshrc`:

```sh
alias recompile-wm='~/.config/chadwm/scripts/recompile.sh'
```

### 7. Iniciar

**Pela tela de login:** crie `/usr/share/xsessions/chadwm.desktop`, trocando `USUARIO` pelo seu, e escolha `chadwm` ao entrar.

```ini
[Desktop Entry]
Name=chadwm
Comment=dwm made beautiful
Exec=/home/USUARIO/.config/chadwm/scripts/run.sh
Type=Application
```

**Pelo terminal:** `startx ~/.config/chadwm/scripts/run.sh`

O `run.sh` também inicia o papel de parede, picom, as notificações, flameshot, a barra e o eww.

## Atalhos

`Super` é a tecla Windows/Command. **`Super + S` mostra a lista completa** a qualquer momento. Os principais:

| Atalho | Ação |
|---|---|
| `Super` `Super` | Abrir/fechar o menu lateral |
| `Super + Space` | Abrir aplicativos (rofi) |
| `Super + Return` | Terminal (alacritty) |
| `Super + T` | Monitor do sistema |
| `Super + Shift + B` | Bluetooth |
| `Super + Backspace` | Menu de energia: bloquear, desligar, reiniciar, suspender, sair |
| `Super + Shift + Backspace` | Alternar teclado us/br |
| `Super + U` / `Super + Ctrl + U` | Captura de área / tela inteira |
| `Super + Q` | Fechar janela |
| `Super + J` / `K` | Focar próxima / anterior |
| `Super + Shift + J` / `K` | Mover a janela na pilha |
| `Super + H` / `L` | Diminuir / aumentar a área principal |
| `Super + F` | Tela cheia |
| `Super + Shift + Space` | Janela flutuante |
| `Super + E` / `Super + Shift + E` | Esconder / restaurar janela |
| `Super + 1..6` | Ir para a tag |
| `Super + Shift + 1..6` | Mover a janela para a tag |
| `Super + Shift + T` / `Super + Shift + F` | Layout tile / monocle |
| `Super + Ctrl + Space` ou clique no ícone de layout | Alternar entre os dois |
| `Super + Shift + R` | Reiniciar o chadwm |
| `Super + Shift + Q` | Sair |

## Personalização

Atalhos, regras de janelas, tags e aparência ficam em `chadwm/config.def.h`. Depois de editar, rode:

```sh
recompile-wm
```

Edite sempre o `config.def.h`: o `config.h` é gerado a partir dele e apagado a cada compilação.

| O quê | Onde |
|---|---|
| Tempo do toque duplo | `doubletapms` em `chadwm/config.def.h` (`0` desativa) |
| Programas ao iniciar, papel de parede | `scripts/run.sh` |
| Barra | `scripts/bar.sh` |
| Tela de bloqueio | `scripts/auth_pill.py` (campo de senha) e `scripts/lock-bg.sh` (fundo) |
| Notificações: tamanho, tempo na tela, cores | constantes e `CSS` em `scripts/notifications.py` |
| Cantos arredondados | `corner-radius` em `picom/picom.conf` (e `systrayendpad` em `chadwm/config.def.h`) |
| Menu lateral | `~/.config/eww` |
| Cidade do clima | `CITY`, `LATITUDE` e `LONGITUDE` em `~/.config/eww/scripts/weather` |

Para trocar o tema, crie o seu a partir do tundra e mude o nome em:

- `chadwm/config.def.h`: `#include "themes/tundra.h"`
- `scripts/bar.sh`: `bar_themes/tundra`
- `~/.config/eww/eww.scss`: `scss/themes/tundra.scss`
- `scripts/panel.py`: as cores em `PALETTE` (monitor do sistema e Bluetooth)
- `rofi/themes/tundra.rasi`: as cores no início do arquivo

## O que é específico da minha máquina

- **Temperatura no menu:** lê o sensor `k10temp-pci-00c3`, de CPUs AMD. Ajuste em `var.yuck`.
- **Atualizações:** o menu lateral conta os pacotes com o `checkupdates`, do Arch, e por isso mostra 0 no Ubuntu.
- **Teclado:** o `run.sh` configura os layouts `us,br`.
- **picom:** usa o backend `glx`. Se houver problemas de vídeo, remova a linha `backend` do `picom.conf`.

## Créditos

- [siduck/chadwm](https://github.com/siduck/chadwm), o projeto original, e [eProTaLT83](https://www.reddit.com/user/eProTaLT83), autor de vários dos patches
- [dwm](https://dwm.suckless.org/), do suckless
- [eww](https://github.com/elkowar/eww), do elkowar
- [rofi-power-menu](https://github.com/jluttine/rofi-power-menu), usado no menu de energia
- [Open-Meteo](https://open-meteo.com), de onde vem a previsão do tempo
- [Simple Icons](https://simpleicons.org) (CC0), de onde vem o desenho do logo do Obsidian
- [fet.sh](https://github.com/6gk/fet.sh), usado no script de fetch do eww

Licença MIT/X Consortium, a mesma do dwm. Veja [LICENSE](LICENSE).
