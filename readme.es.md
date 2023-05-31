<p align="center">
    <img src=".github/resources/logos/logo-500px.gif" width="80">
    <h2 align="center">Dotfiles</h2>
    <p  align="center">
        <a href="#">Iardo</a> <b><i>archivos de configuracion</i></b> personales<br>
        <sub>✨ Automatiza la configuracion de tu maquina ✨<sub>
    <p>
    <p  align="center">
        <img src=".github/resources/badges/badge-platform-blue.svg">
    </p>
</p>

Archivos de configuración personales y el instalador que reconstruye una máquina a partir de ellos.
Cada máquina es un manifiesto en `host/`, y el instalador hace que el sistema coincida con él.

## Requisitos

- [Fedora](https://fedoraproject.org/), macOS en Apple Silicon o Windows.
- Nada más, la instalación pone lo que necesita.

## Instalación

En una máquina nueva, descarga el repo con [Download ZIP](https://github.com/Iardo/dotfiles/archive/refs/heads/main.zip) y descomprímelo.
Corre los comandos de tu sistema dentro de la carpeta descomprimida, con tu usuario, no como root en Fedora o macOS.
La instalación solo corre desde `~/works/iardo/software/gitrepo/dotfiles` y pide mover la carpeta ahí.
Desde cualquier otra carpeta pide moverla ahí, si respondes que no, no instala nada.

El comando de tu sistema acepta estas opciones, el `.bat` recibe primero el host y después las opciones.

| Opción              | Qué hace                                                            |
|---------------------|---------------------------------------------------------------------|
| `--dest <carpeta>`  | Define dónde queda el repo, en vez de la carpeta de arriba          |
| `--host <nombre>`   | La carpeta de `host/` que se aplica, queda recordada                |
| `--local <carpeta>` | Usa esa carpeta como el repo                                        |
| `--repo <url>`      | De dónde clonar, solo cuando el script llega por `curl`             |
| `--skip-path-check` | Corre desde donde está la carpeta, sin moverla                      |
| `-y`, `--yes`       | No pregunta antes de mover, instalar o aplicar                      |

### Fedora

```sh
python3 source/dotfiles-install/bootstrap.py --host iardo-desktop-game-gnu
```

### macOS

El primer comando instala Python y git de Apple, espera a que termine.

```sh
xcode-select --install
python3 source/dotfiles-install/bootstrap.py --host iardo-macmini
```

### Windows

Haz doble clic en `source\dotfiles-install\bootstrap.win.bat`, o córrelo desde una terminal.

```bat
source\dotfiles-install\bootstrap.win.bat iardo-desktop-game-win
```

- Si Windows dice que protegió tu PC, abre `Más información` y elige `Ejecutar de todas formas`.
- Si no encuentra `winget`, actualiza `Instalador de aplicación` desde la Microsoft Store.
- Un host con `autologon` abre una ventana que pide tu contraseña una vez, en una cuenta Microsoft no es el PIN. Desde entonces el equipo inicia sesión solo, así que quien lo encienda entra en tu cuenta.
- Un host con `boot-order` mantiene Fedora primero en el firmware, las actualizaciones de Windows lo mueven. Cuando una deja Windows primero, arranca una vez y el siguiente reinicio vuelve a GRUB.
- Un host con `github-repos` necesita las claves SSH en `~/.ssh` y un `gh auth login`, sin él no se clonan los repos privados. Vuelve a correr la instalación después.

## Uso

```sh
./run.py plan     # muestra qué difiere del host
./run.py apply    # lo corrige, pregunta antes de cambiar nada
./run.py test     # corre las pruebas de cada módulo
```

`plan` y `apply` aceptan estas opciones.

| Opción            | Qué hace                                                          |
|-------------------|-------------------------------------------------------------------|
| `<fase ...>`      | Solo esas fases, por ejemplo `apply links`                        |
| `--app <nombre>`  | Solo esa app, se puede repetir                                    |
| `--backup`        | Solo `apply`, guarda como `.bak` los archivos reales que estorban |
| `--dry-run`       | Solo `apply`, imprime los comandos sin ejecutarlos                |
| `--host <nombre>` | Otro host en vez del recordado                                    |
| `-v`              | Muestra también lo que ya está en su sitio                        |
| `-y`, `--yes`     | Solo `apply`, no pregunta antes de aplicar                        |

Los demás comandos están en el [readme del instalador](source/dotfiles-install/readme.md).

Con los alias de la shell cargados, `dotfiles-sync plan` y `dotfiles-sync apply` además sincronizan los specs y los perfiles de Bruno.

### Trabajo pendiente

`tasks.py`, en el `PATH` con la configuración de la shell, lista lo que falta por hacer en el repo donde estás.
Lee `docs/plans`, `docs/specs` y `docs/todo.md`, así que sirve en cualquier repo que los tenga.

| Opción        | Qué hace                               |
|---------------|----------------------------------------|
| `<ruta>`      | Una carpeta de otro repo, no el actual |
| `-a`, `--all` | Lista también lo terminado o archivado |

### Repos atrasados respecto a su remoto
`repos-check`, cargado por la configuración de PowerShell y zsh, lista los repos de `~/works` atrasados o reescritos en su remoto.
Al entrar en un repo desde la shell se revisa solo ese. La parte de zsh aún no está probada.

| Opción          | Qué hace                                                       |
|-----------------|----------------------------------------------------------------|
| `--all`         | Lista también los repos que están al día                       |
| `--here`        | Solo el repo de la carpeta actual, sin salida si está al día   |
| `--no-fetch`    | Compara con el último fetch, sin usar la red                   |
| `--root <ruta>` | Revisa otra carpeta en lugar de `~/works`                      |
| `--update`      | Hace fast forward, y pregunta antes de cada `git reset --hard` |

---

## Documentación

- El instalador y su catálogo: [source/dotfiles-install/readme.md](source/dotfiles-install/readme.md)
- Los manifiestos de host: [host/readme.md](host/readme.md)
- Runbooks, qué hacer cuando algo falla: [docs/runbooks](docs/runbooks)
- Machine identity de Infisical: [docs/guides/infisical-machine-identity.md](docs/guides/infisical-machine-identity.md)
- Solución de problemas: [docs/guides/troubleshooting.md](docs/guides/troubleshooting.md)

## Módulos

| Módulo | Descripción |
| ----- | ------ |
| [core](source/dotfiles-core/readme.md) | Código compartido entre los módulos. |
| [emulator](source/dotfiles-emulator/readme.md) | Prueba un host en una máquina virtual desechable. |
| [image](source/dotfiles-image/readme.md) | Construye el ISO que instala Fedora y aplica un host. |
| [install](source/dotfiles-install/readme.md) | El instalador y su catálogo de apps. |
| [release](source/dotfiles-release/readme.md) | Versiona el repo y prepara el release en GitHub. |
| [sync](source/dotfiles-sync/readme.md) | Enlaza los specs y los perfiles de Bruno. |

## Versión

- El número actual está en [version](version).
- Los cambios están en [CHANGELOG.md](CHANGELOG.md).

## Licencia

[MIT License](LICENSE)

Los componentes de terceros conservan su propia licencia, en [licenses/](licenses/).
