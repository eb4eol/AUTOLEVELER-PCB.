# AUTOLEVELER PCB

**Open-source PCB milling and probing helper for CNC machines running FluidNC.**

AUTOLEVELER PCB is a Windows-oriented desktop application for working with PCB milling workflows using FluidNC, with USB/serial and Wi-Fi/WebSocket connection options. The stable starting point prepared for this project is **V3.100**, tested by its original maintainer on their CNC. Hardware configurations vary, so every user must validate settings and movements on their own machine.

## Features

- FluidNC connection over serial/USB or Wi-Fi/WebSocket.
- Manual machine movement controls.
- PCB probing/sampling workflow and Z compensation workflow.
- G-code viewing/editing workflow.
- Main and expanded communication consoles.
- GOTO ZERO return sequence (raise Z for clearance, return XY, then Z0).

## Requirements

- Windows (the included build script is for Windows).
- Python 3.10+ recommended.
- FluidNC CNC controller and a properly configured machine.

Dependencies are listed in `requirements.txt`.

## Run from source

1. Install Python.
2. Open a terminal in this folder.
3. Install dependencies: `python -m pip install -r requirements.txt`
4. Run: `python main.py`

## Build a Windows executable

Run `GENERAR_EXE.bat` from this folder. It installs the listed dependencies and PyInstaller, then creates the executable folder under `dist`.

## Safety

This software can send movement and machining commands to CNC equipment. **Use at your own risk.** Before running a program, verify the machine coordinate system, work offsets, probe wiring and polarity, travel limits, tool clearance, spindle state, feeds, speeds and G-code. Test new or modified builds with the tool clear of the workpiece and with short, controlled movements. Do not rely on this software as a safety system or emergency stop.

## Contributions

Bug reports, documentation improvements and pull requests are welcome. See `CONTRIBUTING.md`.

## License

This repository is intended to be released under **GNU GPL-3.0-or-later**. See the `LICENSE` file for the full GNU General Public License version 3 text. This project is offered under GPL-3.0-or-later.

---

# AUTOLEVELER PCB (Español)

Aplicación de escritorio para facilitar el trabajo de fresado de PCB y palpado/nivelado con CNC y FluidNC. La versión de referencia inicial es V3.100, probada por su mantenedor en su propia CNC. Las configuraciones de máquina varían; cada usuario debe comprobar cuidadosamente los movimientos y ajustes en su máquina.

Funciones: conexión USB/serie y Wi-Fi/WebSocket, movimiento manual, flujo de palpado de PCB y compensación Z, editor G-code, consola ampliada y retorno GOTO CERO.

El programa puede enviar órdenes de movimiento a una CNC. Verifica coordenadas, offsets, límites, sonda, herramienta, velocidades y código antes de ejecutar. Prueba los cambios con la herramienta despejada. No sustituye a los sistemas de seguridad ni al paro de emergencia.

Se aceptan informes de errores, mejoras de documentación y propuestas de cambios.
