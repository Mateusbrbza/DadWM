# dadwm

Meu gerenciador de janelas para X11: um fork do [chadwm](https://github.com/siduck/chadwm) (que por sua vez é um [dwm](https://dwm.suckless.org/) 6.5 com patches), ajustado para o meu uso no dia a dia.

É um projeto pessoal, feito para a minha máquina (Ubuntu 24.04, CPU e GPU AMD, teclado us/br). Pode servir de base para o seu, mas espere ter que adaptar algumas coisas: veja [O que é específico da minha máquina](#o-que-é-específico-da-minha-máquina).

O binário, as pastas e os scripts continuam se chamando `chadwm`.

## O que este fork tem de diferente

- **Super duas vezes** abre e fecha o menu lateral (eww), sem atrapalhar os outros atalhos com Super.
- **Monitor do sistema** próprio, com processos e recursos, navegação no estilo do vim e sem instalar outro aplicativo.
- **Painel de Bluetooth** no mesmo estilo, para conectar, parear e esquecer dispositivos.
- **Central de notificações** própria: a lista abre pela barra, o clique leva até a janela do aplicativo e o Pomodoro segura os popups.
- **Janelas sobrepostas** (`isoverlay` nas regras): ficam na frente de tudo, em todas as tags, com o foco preso até fechar, como o rofi.
- **`recompile-wm`**: compila, instala e reinicia o chadwm sem encerrar a sessão.
- **Tela de bloqueio** com o papel de parede atual desfocado e só um campo de senha, no estilo do hyprlock (usa o xsecurelock).
- Menu de energia, lista de atalhos, alternância de teclado us/br e tema tundra em tudo.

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

## Uso

`Super` é a tecla Windows/Command. **`Super + S` mostra a lista de atalhos** a qualquer momento. Os principais:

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

### Menu lateral

Abre com `Super` duas vezes ou pelo primeiro botão da barra. Mostra uso de CPU, memória e disco, temperatura, volume do som e do microfone, data, clima e um timer Pomodoro, que continua contando com o menu fechado. O primeiro botão de baixo silencia as notificações; os outros abrem, em ordem, o monitor do sistema, o Bluetooth e o menu de energia.

### Monitor do sistema

Abre com `Super + T` ou pelo botão de pulso do menu lateral. É somente para visualização.

| Tecla | Ação |
|---|---|
| `j` / `k` | Mover na lista |
| `h` / `l` | Trocar a coluna de ordenação |
| `Tab` | Alternar entre Processes e Resources |
| `g` / `G` | Início / fim |
| `Ctrl + D` / `Ctrl + U` | Meia página para baixo / cima |
| `/` | Buscar por nome ou PID |
| `q` ou `Esc` | Fechar (clicar fora também fecha) |

### Bluetooth

Abre com `Super + Shift + B` ou pelo botão de Bluetooth do menu lateral. A aba Devices mostra os dispositivos pareados; a Nearby procura novos.

| Tecla | Ação |
|---|---|
| `j` / `k` | Mover na lista |
| `Enter` | Conectar / desconectar; na aba Nearby, parear |
| `Tab` | Alternar entre Devices e Nearby |
| `x` | Esquecer o dispositivo (pede confirmação) |
| `p` | Ligar / desligar o Bluetooth |
| `q` ou `Esc` | Fechar |

### Notificações

A barra mostra quantas notificações estão guardadas. Clique no número para abrir a lista, com as mais novas em cima.

| Ação | O que faz |
|---|---|
| Botão esquerdo, no popup ou na lista | Ir para a janela do aplicativo |
| Botão direito, no popup ou na lista | Apagar a notificação |
| `Clear all` | Apagar todas |
| `q`, `Esc`, clicar fora ou de novo na barra | Fechar a lista |

Enquanto o Pomodoro do menu lateral está rodando, ou com as notificações silenciadas no sino do menu, nada aparece na tela: as notificações vão direto para a lista e um aviso no fim diz quantas chegaram. A lista guarda até 100 e se perde ao sair da sessão.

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
- **Atualizações:** a barra usa o `apt`. O menu lateral usa o `checkupdates`, do Arch, e por isso mostra 0 no Ubuntu.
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
