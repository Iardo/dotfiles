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

- [Fedora](https://fedoraproject.org/)
- [Python 3](https://www.python.org/)
- [PyYAML](https://pyyaml.org/)

## Instalación

En un Fedora recién instalado, esto prepara la máquina y aplica el host.

```sh
source/dotfiles-install/bootstrap.py
```

## Uso

```sh
./run.py plan     # muestra qué difiere del host
./run.py apply    # lo corrige, pregunta antes de cambiar nada
./run.py test     # corre las pruebas de cada módulo
```

Con los alias de la shell cargados, `dotfiles-sync plan` y `dotfiles-sync apply` además sincronizan los specs y los perfiles de Bruno.

---

## Documentación

- El instalador y su catálogo: [source/dotfiles-install/readme.md](source/dotfiles-install/readme.md)
- Los manifiestos de host: [host/readme.md](host/readme.md)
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
