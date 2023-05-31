<p align="center">
    <img src="https://raw.githubusercontent.com/iardo/dotfiles/master/.gitresources/logo-500px.gif" width="80">
    <h2 align="center">Dotfiles</h2>
    <p  align="center">
        <a href="#">Iardo</a> <b><i>archivos de configuracion</i></b> personales<br>
        <sub>✨ Automatiza la configuracion de tu maquina ✨<sub>
    <p>
    <p  align="center">
        <img src="https://raw.githubusercontent.com/iardo/dotfiles/master/.gitresources/badge-platform-blue.svg?sanitize=true">
    </p>
</p>

Archivos de configuración personales y el instalador que reconstruye una máquina a partir de ellos.
Cada máquina es un manifiesto en `host/`, y el instalador hace que el sistema coincida con él.

## Estructura

- `config/app`: la configuración de cada app, enlazada en la carpeta personal.
- `config/etc`: los archivos del sistema, que se copian a `/etc` porque SELinux no deja a los servicios leer `/home`.
- `emulator`: prueba un host en una máquina virtual desechable, desde el instalador o desde el ISO.
- `host`: una carpeta por máquina, con las apps, el hardware, el sistema y las herramientas que necesita.
- `image`: construye el ISO que instala Fedora y luego aplica un host.
- `release`: versiona el repo y prepara un release en borrador en GitHub con el ISO instalador.
- `install`: el instalador, su catálogo de apps y sus pruebas.
- `static`: tipografías y otros archivos estáticos.

## Uso

El instalador necesita `python3` y `PyYAML`, y pide `sudo` solo cuando un comando lo necesita.

```bash
source/install/main.py plan     # muestra qué difiere, sale con 1 si algo difiere
source/install/main.py apply    # pregunta antes de cambiar nada
```

En un Fedora recién instalado, `source/install/bootstrap.py` prepara la máquina y aplica el host.
Con los alias de la shell cargados, `dotfiles-sync plan` y `dotfiles-sync apply` hacen lo mismo.
Cómo funcionan el catálogo y los manifiestos está en `source/install/readme.md` y `host/readme.md`, el ISO en `source/image/readme.md`, la máquina virtual en `source/emulator/readme.md` y los releases en `source/release/readme.md`.

## Licencia

[**The UNLICENCE<sup>©</sup>**](http://unlicense.org/)
