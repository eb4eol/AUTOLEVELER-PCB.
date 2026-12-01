import sys
import re
import time
import math
import os
import pathlib
import hashlib
import csv
import datetime
import logging
import traceback
import faulthandler
import threading
import queue
import socket
import subprocess
import serial
import serial.tools.list_ports
import websocket

# Escalado global proporcional de la interfaz Qt (V3.03)
os.environ.setdefault("QT_SCALE_FACTOR", "1.15")

from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, QSettings, QEvent, QThread, Signal, QSize
from PySide6.QtGui import QPainter, QPen, QColor, QFont, QSyntaxHighlighter, QTextCharFormat, QPixmap, QIcon, QPolygonF, QCursor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QVBoxLayout,
    QHBoxLayout, QGridLayout, QFrame, QPushButton, QDoubleSpinBox,
    QGroupBox, QComboBox, QCheckBox, QSlider, QDialog, QTableWidget,
    QTableWidgetItem, QHeaderView, QPlainTextEdit, QFileDialog, QMessageBox,
    QWidget, QSplitter, QLineEdit, QTextEdit, QSpinBox, QStyle,
    QFormLayout, QProgressBar, QSizePolicy, QMenu, QRadioButton, QButtonGroup, QSplashScreen
)

FONDO = "#20242b"
PANEL = "#292f38"
BORDE = "#414955"
TEXTO = "#e5e9ef"
AMARILLO = "#f0c000"
VERDE = "#35c879"
ROJO = "#e45b5b"


class StopSignWidget(QWidget):
    """Señal STOP octogonal dibujada en Qt, nítida a cualquier escala."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(142, 142)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        # Octógono regular con ligera sombra roja.
        points = [QPointF(43, 5), QPointF(99, 5), QPointF(137, 43),
                  QPointF(137, 99), QPointF(99, 137), QPointF(43, 137),
                  QPointF(5, 99), QPointF(5, 43)]
        polygon = QPolygonF(points)
        painter.setPen(QPen(QColor(115, 10, 18, 150), 8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.setBrush(QColor('#b91622'))
        painter.drawPolygon(polygon)
        inner = [QPointF(45, 13), QPointF(97, 13), QPointF(129, 45),
                 QPointF(129, 97), QPointF(97, 129), QPointF(45, 129),
                 QPointF(13, 97), QPointF(13, 45)]
        painter.setPen(QPen(QColor('#ffffff'), 4))
        painter.setBrush(QColor('#d51e2b'))
        painter.drawPolygon(QPolygonF(inner))
        painter.setPen(QColor('white'))
        font = QFont('Arial', 23, QFont.Weight.Black)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, 'STOP')
        painter.end()


class ConfirmacionSondaDialog(QDialog):
    """Panel premium de preparación de sonda; conserva aceptar/cancelar."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AUTOLEVELER PCB · Preparar palpado")
        self.setModal(True)
        self.setFixedSize(690, 555)
        self.setStyleSheet("""
            QDialog { background:#101b29; color:#f1f5fa; }
            QLabel#brand { color:#f4f7fb; font-size:22px; font-weight:900; }
            QLabel#eyebrow { color:#ffcf43; font-size:11px; font-weight:900; letter-spacing:1px; }
            QLabel#heading { color:#f4f7fb; font-size:23px; font-weight:900; }
            QLabel#subheading { color:#c7d4e2; font-size:13px; }
            QFrame#topbar { background:#17283b; border:1px solid #168bc5; border-radius:12px; }
            QFrame#steps { background:#1b2b3d; border:1px solid #398fbd; border-radius:12px; }
            QLabel#step { color:#f1f5fa; font-size:14px; font-weight:700; }
            QLabel#stepIcon { color:#55d8ff; font-size:21px; font-weight:900; }
            QPushButton { border-radius:9px; padding:11px 18px; min-height:25px; font-size:14px; font-weight:900; }
            QPushButton#start { background:#087b43; color:white; border:2px solid #36e58b; }
            QPushButton#start:hover { background:#0a9653; }
            QPushButton#cancel { background:#26394c; color:#e4ebf1; border:1px solid #7194b1; }
            QPushButton#cancel:hover { background:#344d65; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        top = QFrame(); top.setObjectName('topbar')
        top_layout = QHBoxLayout(top); top_layout.setContentsMargins(18, 12, 18, 12)
        brand_icon = QLabel('▦'); brand_icon.setStyleSheet('color:#35dfff;font-size:32px;font-weight:900;')
        brand = QLabel('AUTOLEVELER PCB'); brand.setObjectName('brand')
        attention = QLabel('⚠  ATENCIÓN'); attention.setStyleSheet('color:#ffd43b;background:#493b12;border:1px solid #e7b91e;border-radius:7px;padding:7px 12px;font-size:14px;font-weight:900;')
        top_layout.addWidget(brand_icon); top_layout.addWidget(brand); top_layout.addStretch(1); top_layout.addWidget(attention)
        root.addWidget(top)

        center = QHBoxLayout(); center.setContentsMargins(12, 4, 12, 4); center.setSpacing(20)
        center.addWidget(StopSignWidget(), 0, Qt.AlignmentFlag.AlignVCenter)
        separator = QFrame(); separator.setFrameShape(QFrame.Shape.VLine); separator.setStyleSheet('color:#247ca8;')
        center.addWidget(separator)
        text_col = QVBoxLayout(); text_col.setSpacing(8)
        heading = QLabel('PREPARAR PALPADO'); heading.setObjectName('heading')
        sub = QLabel('Antes de iniciar el muestreo, comprueba las conexiones.')
        sub.setObjectName('subheading'); sub.setWordWrap(True)
        vacuum = QLabel('Enciende la bomba de vacío para dejar la PCB bien pegada a la mesa.')
        vacuum.setStyleSheet('color:#f4f7fb;font-size:13px;font-weight:700;')
        vacuum.setWordWrap(True)
        text_col.addWidget(heading); text_col.addWidget(sub); text_col.addSpacing(4); text_col.addWidget(vacuum); text_col.addStretch(1)
        center.addLayout(text_col, 1)
        root.addLayout(center)

        steps = QFrame(); steps.setObjectName('steps')
        steps_layout = QVBoxLayout(steps); steps_layout.setContentsMargins(18, 10, 18, 10); steps_layout.setSpacing(8)
        for symbol, message in [('⌁', '1. Conecta los cables de la sonda.'), ('▦', '2. Comprueba el contacto con la placa.'), ('✓', '3. Verifica que todo está preparado.')]:
            line = QHBoxLayout(); icon = QLabel(symbol); icon.setObjectName('stepIcon'); icon.setFixedWidth(42)
            label = QLabel(message); label.setObjectName('step')
            line.addWidget(icon); line.addWidget(label, 1); steps_layout.addLayout(line)
        root.addWidget(steps)

        note = QLabel('Comprueba que la placa está bien sujeta antes de iniciar el muestreo.')
        note.setStyleSheet('color:#aebdca;font-size:11px;'); note.setWordWrap(True)
        root.addWidget(note)
        buttons = QHBoxLayout(); buttons.setSpacing(12)
        cancel = QPushButton('CANCELAR'); cancel.setObjectName('cancel'); cancel.clicked.connect(self.reject)
        start_btn = QPushButton('▶   INICIAR MUESTREO'); start_btn.setObjectName('start'); start_btn.setDefault(True); start_btn.clicked.connect(self.accept)
        buttons.addWidget(cancel); buttons.addWidget(start_btn, 1)
        root.addLayout(buttons)


class MuestreoTerminadoDialog(QDialog):
    """Aviso final que recuerda retirar los cables tras completar el muestreo."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AUTOLEVELER PCB · Muestreo terminado")
        self.setModal(True)
        self.setFixedSize(570, 360)
        self.setStyleSheet("""
            QDialog { background:#101b29; color:#f1f5fa; }
            QLabel#brand { color:#f4f7fb; font-size:19px; font-weight:900; }
            QLabel#eyebrow { color:#63e6a4; font-size:11px; font-weight:900; letter-spacing:1px; }
            QLabel#heading { color:#f4f7fb; font-size:23px; font-weight:900; }
            QLabel#body { color:#c7d4e2; font-size:13px; }
            QFrame#topbar { background:#17283b; border:1px solid #168bc5; border-radius:12px; }
            QFrame#reminder { background:#1b2b3d; border:1px solid #398fbd; border-radius:12px; }
            QPushButton { border-radius:9px; padding:11px 22px; min-height:24px; font-size:14px; font-weight:900; }
            QPushButton#accept { background:#087b43; color:white; border:2px solid #36e58b; }
            QPushButton#accept:hover { background:#0a9653; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(13)
        top = QFrame(); top.setObjectName("topbar")
        top_layout = QHBoxLayout(top); top_layout.setContentsMargins(16, 10, 16, 10)
        brand = QLabel("▦  AUTOLEVELER PCB"); brand.setObjectName("brand")
        eyebrow = QLabel("✓  PROCESO FINALIZADO"); eyebrow.setObjectName("eyebrow")
        top_layout.addWidget(brand); top_layout.addStretch(1); top_layout.addWidget(eyebrow)
        root.addWidget(top)
        center = QVBoxLayout(); center.setSpacing(5)
        check = QLabel("✓")
        check.setAlignment(Qt.AlignmentFlag.AlignCenter)
        check.setFixedSize(66, 66)
        check.setStyleSheet("background:#087b50;color:white;border:3px solid #66e6a5;border-radius:33px;font-size:42px;font-weight:900;")
        center.addWidget(check, 0, Qt.AlignmentFlag.AlignHCenter)
        heading = QLabel("¡MUESTREO TERMINADO!"); heading.setObjectName("heading")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        body = QLabel("La medición de la placa ha finalizado correctamente.")
        body.setObjectName("body"); body.setAlignment(Qt.AlignmentFlag.AlignCenter)
        center.addWidget(heading); center.addWidget(body)
        root.addLayout(center)
        reminder = QFrame(); reminder.setObjectName("reminder")
        reminder_layout = QHBoxLayout(reminder); reminder_layout.setContentsMargins(16, 13, 16, 13)
        cable = QLabel("⌁"); cable.setStyleSheet("color:#ffbd55;font-size:34px;font-weight:900;")
        message = QLabel("IMPORTANTE: RETIRA LOS CABLES\nDesconecta los cables de la sonda antes de continuar.")
        message.setStyleSheet("color:#f4f7fb;font-size:13px;font-weight:800;")
        message.setWordWrap(True)
        reminder_layout.addWidget(cable); reminder_layout.addWidget(message, 1)
        root.addWidget(reminder)
        accept = QPushButton("ACEPTAR"); accept.setObjectName("accept"); accept.clicked.connect(self.accept)
        root.addWidget(accept)


class DialogoTransferenciaGcode(QDialog):
    """Pregunta explícitamente si se activa el G-code compensado en la pantalla principal."""
    def __init__(self, nombre_archivo, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Muestreo finalizado")
        self.setModal(True)
        self.setFixedWidth(430)
        self.setStyleSheet("""
            QDialog { background:#202a36; color:#edf3f8; }
            QLabel#eyebrow { color:#55d8a0; font-size:10px; font-weight:800; letter-spacing:1px; }
            QLabel#heading { color:#f4f7fb; font-size:19px; font-weight:800; }
            QLabel#body { color:#b8c5d0; font-size:12px; }
            QFrame#fileCard { background:#293746; border:1px solid #40576b; border-radius:9px; }
            QLabel#filename { color:#6fe0a8; font-size:12px; font-weight:800; }
            QPushButton { border-radius:7px; padding:10px 15px; min-height:20px; font-size:11px; font-weight:800; }
            QPushButton#yes { background:#25a96b; color:white; border:1px solid #36c982; }
            QPushButton#yes:hover { background:#2fc17c; }
            QPushButton#no { background:#354454; color:#e4ebf1; border:1px solid #52677b; }
            QPushButton#no:hover { background:#405367; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 19, 22, 18)
        root.setSpacing(11)

        eyebrow = QLabel("COMPENSACIÓN TERMINADA")
        eyebrow.setObjectName("eyebrow")
        root.addWidget(eyebrow)

        heading = QLabel("El G-code compensado está preparado")
        heading.setObjectName("heading")
        heading.setWordWrap(True)
        root.addWidget(heading)

        body = QLabel("El fichero compensado se ha generado correctamente. ¿Quieres pasarlo a la ventana principal para revisarlo antes de ejecutar?")
        body.setObjectName("body")
        body.setWordWrap(True)
        root.addWidget(body)

        file_card = QFrame()
        file_card.setObjectName("fileCard")
        file_layout = QVBoxLayout(file_card)
        file_layout.setContentsMargins(13, 10, 13, 10)
        file_label = QLabel(nombre_archivo)
        file_label.setObjectName("filename")
        file_label.setWordWrap(True)
        file_layout.addWidget(file_label)
        root.addWidget(file_card)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        no_btn = QPushButton("CANCELAR")
        no_btn.setObjectName("no")
        no_btn.clicked.connect(self.reject)
        yes_btn = QPushButton("ACEPTAR · PASAR A PRINCIPAL")
        yes_btn.setObjectName("yes")
        yes_btn.setDefault(True)
        yes_btn.clicked.connect(self.accept)
        buttons.addWidget(no_btn)
        buttons.addWidget(yes_btn)
        root.addLayout(buttons)


# Registro de diagnóstico para investigar cierres inesperados del EXE.
# El archivo se crea junto al ejecutable (o junto a main.py en modo fuente).
_LOG_DIR = pathlib.Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else pathlib.Path(__file__).resolve().parent
_LOG_PATH = _LOG_DIR / "errores.log"
logging.basicConfig(
    filename=str(_LOG_PATH),
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] [%(threadName)s] %(message)s",
    encoding="utf-8",
    force=True,
)
_logger = logging.getLogger("MKS_TINYBEE_CNC")
try:
    _fault_log = open(_LOG_PATH, "a", encoding="utf-8")
    faulthandler.enable(file=_fault_log, all_threads=True)
except Exception:
    _logger.exception("No se pudo activar faulthandler")

def _registrar_excepcion(tipo, valor, tb):
    _logger.critical("Excepción no controlada", exc_info=(tipo, valor, tb))
    sys.__excepthook__(tipo, valor, tb)

sys.excepthook = _registrar_excepcion
if hasattr(threading, "excepthook"):
    def _registrar_excepcion_hilo(args):
        _logger.critical(
            "Excepción no controlada en hilo %s", args.thread.name if args.thread else "desconocido",
            exc_info=(args.exc_type, args.exc_value, args.exc_traceback),
        )
    threading.excepthook = _registrar_excepcion_hilo


# V2.67: transporte WebSocket compatible con la interfaz serie existente.
# Mantiene un único lector (hilo receptor) y entrega bytes al lector habitual de AUTOLEVELER.
FLUIDNC_WIFI_URL = "ws://192.168.1.10/"

class ConexionFluidNCWebSocket:
    def __init__(self, url, timeout=3.0):
        self.url = url
        self.ws = websocket.create_connection(
            url, timeout=timeout, enable_multithread=True,
            suppress_origin=True
        )
        self.ws.settimeout(0.20)
        self.is_open = True
        self._closing = False
        self._rx = queue.Queue()
        self._pending = bytearray()
        self._pending_lock = threading.Lock()
        self._send_lock = threading.RLock()
        self._receiver = threading.Thread(target=self._receive_loop, name="FluidNC-WebSocket-RX", daemon=True)
        self._receiver.start()

    @property
    def is_open(self):
        return self._is_open

    @is_open.setter
    def is_open(self, value):
        self._is_open = bool(value)

    def _diag(self, detail):
        callback = getattr(self, "diagnostic_callback", None)
        if callback:
            try:
                callback(detail)
            except Exception:
                pass

    def _receive_loop(self):
        self._diag("RX-LECTOR iniciado")
        while not self._closing:
            motivo_cierre = "salida solicitada"
            try:
                message = self.ws.recv()
            except (websocket.WebSocketTimeoutException, socket.timeout, TimeoutError):
                continue
            except websocket.WebSocketConnectionClosedException as exc:
                motivo_cierre = f"WebSocket cerrado durante recv: {exc!r}"
            except Exception as exc:
                motivo_cierre = f"Excepción recv {type(exc).__name__}: {exc!r}"
            else:
                if message is None:
                    motivo_cierre = "recv devolvió None (socket cerrado)"
                else:
                    if isinstance(message, bytes):
                        payload, tipo = message, "BINARIO"
                    else:
                        payload, tipo = str(message).encode("utf-8", errors="replace"), "TEXTO"
                    if payload:
                        self._diag(f"RX-LECTOR mensaje {tipo} {len(payload)} bytes")
                        if not payload.endswith(b"\n"):
                            payload += b"\n"
                        self._rx.put(payload)
                    continue

            # Se perdió el enlace. No abandonar el lector: intentar reconstruir
            # el WebSocket en segundo plano, sin bloquear la interfaz gráfica.
            self.is_open = False
            self._diag("RX-LECTOR pérdida de enlace: " + motivo_cierre)
            try:
                self.ws.close()
            except Exception:
                pass
            intento = 0
            while not self._closing:
                intento += 1
                self._diag(f"RECONEXION WiFi intento {intento}; espera 3 s")
                if self._closing:
                    break
                time.sleep(3)
                try:
                    nuevo_ws = websocket.create_connection(
                        self.url, timeout=3.0, enable_multithread=True,
                        suppress_origin=True
                    )
                    nuevo_ws.settimeout(0.20)
                    with self._send_lock:
                        self.ws = nuevo_ws
                        self.is_open = True
                        nuevo_ws.send("?", opcode=websocket.ABNF.OPCODE_TEXT)
                    self._diag(f"RECONEXION WiFi completada intento={intento}; consulta ? enviada")
                    break
                except Exception as exc:
                    self.is_open = False
                    self._diag(f"RECONEXION WiFi fallo intento={intento}: {type(exc).__name__}: {exc}")
                    try:
                        nuevo_ws.close()
                    except Exception:
                        pass
        self.is_open = False
        self._diag("RX-LECTOR detenido: cierre solicitado")

    def read(self, size=1):
        if size <= 0:
            return b""
        with self._pending_lock:
            while len(self._pending) < size:
                try:
                    self._pending.extend(self._rx.get_nowait())
                except queue.Empty:
                    break
            if not self._pending:
                return b""
            count = min(size, len(self._pending))
            result = bytes(self._pending[:count])
            del self._pending[:count]
            return result

    def write(self, data):
        if not self.is_open:
            raise serial.SerialException("WebSocket FluidNC desconectado")
        raw = bytes(data)
        # Reversion controlada al transporte de V3.34: todos los datos se
        # envian como TEXT, incluido el byte realtime 0x85 (latin-1).
        # Esta prueba revierte exclusivamente el cambio de transporte WiFi.
        text = raw.decode("latin-1")
        try:
            with self._send_lock:
                self.ws.send(text, opcode=websocket.ABNF.OPCODE_TEXT)
            return len(raw)
        except Exception as exc:
            self.is_open = False
            raise serial.SerialException(f"Error enviando por WiFi: {exc}") from exc

    def flush(self):
        # WebSocket conserva el orden de los mensajes; send() ya entrega el mensaje al socket.
        return None

    def reset_input_buffer(self):
        with self._pending_lock:
            self._pending.clear()
            while True:
                try:
                    self._rx.get_nowait()
                except queue.Empty:
                    break

    def close(self):
        self._closing = True
        self.is_open = False
        try:
            self.ws.close()
        except Exception:
            pass


class TrabajadorConexionWiFi(QThread):
    terminado = Signal(object, str)

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        conexion = None
        try:
            conexion = ConexionFluidNCWebSocket(self.url, timeout=3.0)
            conexion.reset_input_buffer()
            conexion.write(b"?")
            conexion.flush()
            self.terminado.emit(conexion, "")
        except Exception as error:
            if conexion is not None:
                try:
                    conexion.close()
                except Exception:
                    pass
            self.terminado.emit(None, str(error))


class TrabajadorConexion(QThread):
    terminado = Signal(object, str)

    def __init__(self, puerto):
        super().__init__()
        self.puerto = puerto

    def run(self):
        conexion = None
        try:
            # La apertura del COM se hace fuera del hilo de la interfaz:
            # algunos drivers USB-serie tardan o se quedan bloqueados al abrir.
            conexion = serial.Serial(
                self.puerto, 115200, timeout=0, write_timeout=1.5
            )
            conexion.reset_input_buffer()
            conexion.write(b"?")
            conexion.flush()
            self.terminado.emit(conexion, "")
        except Exception as error:
            if conexion is not None:
                try:
                    conexion.close()
                except Exception:
                    pass
            self.terminado.emit(None, str(error))


class Panel(QFrame):
    def __init__(self, titulo):
        super().__init__()
        self.setObjectName("panel")
        self.layout_panel = QVBoxLayout(self)
        self.layout_panel.setContentsMargins(12, 12, 12, 12)
        self.layout_panel.setSpacing(10)
        if titulo:
            etiqueta = QLabel(titulo)
            etiqueta.setStyleSheet(
                f"background: transparent; border: 0px; color: {AMARILLO}; font-size: 15px; font-weight: bold;"
            )
            if titulo == "CONTROL DE MÁQUINA":
                etiqueta.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
            self.layout_panel.addWidget(etiqueta)


class ImagenEscalada(QLabel):
    """Roseta gráfica interactiva: mantiene la imagen y detecta pulsación/soltado."""
    def __init__(self, ruta, parent=None):
        super().__init__(parent)
        self.pixmap_original = QPixmap(str(ruta))
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumHeight(200)
        self.setMaximumHeight(340)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setStyleSheet("background:transparent; border:0px;")
        self.setContentsMargins(0, 0, 0, 36)  # desplaza el dibujo unos 5 mm adicionales hacia arriba
        self.iniciar_callback = None
        self.detener_callback = None
        self.ajustar_velocidad_callback = None
        self.velocidad_actual = 700
        self.direccion_pulsada = None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("")
        self.setWhatsThis("")
        self.setStatusTip("")
        self.actualizar_pixmap()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.actualizar_pixmap()

    def actualizar_pixmap(self):
        if not self.pixmap_original.isNull():
            # Renderiza la barra VEL de forma dinámica (no como parte fija de la imagen).
            base = QPixmap(self.pixmap_original)
            painter = QPainter(base)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            w, h = base.width(), base.height()
            # Borrar la zona de barras originales y reconstruir segmentos según la velocidad.
            rx, ry, rw, rh = int(w*0.815), int(h*0.385), int(w*0.052), int(h*0.325)
            painter.fillRect(rx-3, ry-3, rw+6, rh+6, QColor('#06263a'))
            segmentos = 10
            nivel = max(0, min(segmentos, round((self.velocidad_actual-50)/1950*segmentos)))
            alto_seg, espacio = rh/segmentos, rh/segmentos*0.20
            for i in range(segmentos):
                y = ry + rh - (i+1)*alto_seg + espacio/2
                rect = QRectF(rx, y, rw, alto_seg-espacio)
                if i < nivel:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QColor('#13d9f3'))
                else:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QColor('#07506a'))
                painter.drawRoundedRect(rect, 3, 3)
            painter.end()
            zoom = 0.94
            objetivo = self.size() * zoom
            self.setPixmap(base.scaled(objetivo, Qt.AspectRatioMode.KeepAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation))

    def actualizar_velocidad_visual(self, valor):
        self.velocidad_actual = int(valor)
        self.actualizar_pixmap()

    def _coordenadas_imagen(self, pos):
        if self.pixmap_original.isNull():
            return None
        iw, ih = self.pixmap_original.width(), self.pixmap_original.height()
        escala = min(self.width() / iw, self.height() / ih) * 0.94
        dw, dh = iw * escala, ih * escala
        ox, oy = (self.width() - dw) / 2, (self.height() - dh) / 2
        x = (pos.x() - ox) / dw
        y = (pos.y() - oy) / dh
        if not (0 <= x <= 1 and 0 <= y <= 1):
            return None
        return x, y

    def _direccion_en(self, pos):
        punto = self._coordenadas_imagen(pos)
        if punto is None:
            return None
        x, y = punto
        # Zonas normalizadas sobre la imagen aprobada (sin alterar su dibujo).
        # Los botones + y - de VEL también son clicables.
        if x >= 0.775 and x <= 0.915 and y >= 0.17 and y <= 0.43:
            return "VEL+"
        if x >= 0.775 and x <= 0.915 and y >= 0.68 and y <= 0.91:
            return "VEL-"
        cx, cy = 0.350, 0.488
        # STOP central: zona prioritaria para evitar que se interprete como un eje.
        if ((x-cx)/0.060)**2 + ((y-cy)/0.105)**2 <= 1:
            return "STOP"
        zonas = [
            ("Y+", 0.350, 0.205, 0.075, 0.140),
            ("Y-", 0.350, 0.765, 0.075, 0.140),
            ("X-", 0.225, 0.488, 0.075, 0.150),
            ("X+", 0.480, 0.488, 0.075, 0.150),
            ("Z+", 0.640, 0.295, 0.070, 0.190),
            ("Z-", 0.640, 0.690, 0.070, 0.190),
        ]
        for direccion, zx, zy, rx, ry in zonas:
            if ((x-zx)/rx)**2 + ((y-zy)/ry)**2 <= 1:
                return direccion
        return None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            direccion = self._direccion_en(event.position())
            if direccion in ("VEL+", "VEL-"):
                if self.ajustar_velocidad_callback:
                    self.ajustar_velocidad_callback(10 if direccion == "VEL+" else -10)
                event.accept()
                return
            if direccion == "STOP":
                if self.detener_callback:
                    self.detener_callback()
                event.accept()
                return
            if direccion in ("X+", "X-", "Y+", "Y-", "Z+", "Z-"):
                self.direccion_pulsada = direccion
                if self.iniciar_callback:
                    self.iniciar_callback(direccion)
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.direccion_pulsada:
            self.direccion_pulsada = None
            if self.detener_callback:
                self.detener_callback()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event):
        # Si el ratón abandona la roseta mientras está pulsada, se detiene por seguridad.
        if self.direccion_pulsada:
            self.direccion_pulsada = None
            if self.detener_callback:
                self.detener_callback()
        super().leaveEvent(event)


class ResaltadorGCode(QSyntaxHighlighter):
    """Resaltador G-code optimizado: un recorrido regex por línea."""
    def __init__(self, documento):
        super().__init__(documento)
        def formato(color, negrita=False, cursiva=False):
            f = QTextCharFormat()
            f.setForeground(QColor(color))
            if negrita: f.setFontWeight(QFont.Weight.Bold)
            if cursiva: f.setFontItalic(True)
            return f
        self.formatos = {
            'comentario': formato('#8da3bb', cursiva=True),
            'rapido': formato('#ff9a42', True),
            'movimiento': formato('#20c77a', True),
            'codigo': formato('#55d8f4', True),
            'parametro': formato('#e8c66a'),
        }
        # Alternativas ordenadas por prioridad: comentario, G0, G1/G2/G3,
        # resto de G/M y finalmente parámetros numéricos.
        self.patron_unico = re.compile(
            r'(?P<comentario>;.*$)'
            r'|(?P<rapido>\b(?:G0|G00)\b)'
            r'|(?P<movimiento>\b(?:G1|G01|G2|G02|G3|G03)\b)'
            r'|(?P<codigo>\b(?:M[0-9]+|G[0-9]+)\b)'
            r'|(?P<parametro>\b[XYZIJKFRSP][-+]?(?:\d+(?:\.\d*)?|\.\d+)\b)',
            re.IGNORECASE
        )
    def highlightBlock(self, texto):
        for m in self.patron_unico.finditer(texto):
            grupo = m.lastgroup
            if grupo:
                self.setFormat(m.start(), m.end()-m.start(), self.formatos[grupo])


class VistaPreviaGCode(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(300, 280)
        self.segmentos = []
        self.compensated = False
        self.zoom = 1.0
        self.pan = QPointF(0, 0)
        self.linea_actual = 0
        self.posicion_real = None
        self._dragging = False
        self._last_mouse = None
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def cargar(self, codigo):
        self.segmentos = self._interpretar(codigo)
        self.linea_actual = 0
        self.posicion_real = None
        self.zoom = 1.0
        self.pan = QPointF(0, 0)
        self.update()

    def actualizar_progreso(self, linea=0, posicion=None):
        if linea:
            self.linea_actual = max(self.linea_actual, int(linea))
        if posicion is not None:
            self.posicion_real = posicion
        self.update()

    def _interpretar(self, codigo):
        x=y=0.0
        absoluto=True
        unidad=1.0
        modo='G0'
        laser_on=False
        segmentos=[]
        patron=re.compile(r'([A-Z])\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))', re.I)
        for numero_linea, raw in enumerate(codigo.splitlines(), 1):
            linea=raw.split(';',1)[0].upper()
            linea=re.sub(r'\([^)]*\)', '', linea)
            palabras=patron.findall(linea)
            if not palabras:
                continue
            vals={}
            for letra,numero in palabras:
                try: vals[letra]=float(numero)
                except ValueError: pass
            gs=[int(v) for l,v in palabras if l=='G' and float(v).is_integer()]
            ms=[int(v) for l,v in palabras if l=='M' and float(v).is_integer()]
            for m in ms:
                if m in (3,4): laser_on=True
                elif m==5: laser_on=False
            for g in gs:
                if g in (0,1,2,3): modo=f'G{g}'
                elif g==90: absoluto=True
                elif g==91: absoluto=False
                elif g==20: unidad=25.4
                elif g==21: unidad=1.0
            nx=x; ny=y
            if 'X' in vals: nx=vals['X']*unidad if absoluto else x+vals['X']*unidad
            if 'Y' in vals: ny=vals['Y']*unidad if absoluto else y+vals['Y']*unidad
            if nx!=x or ny!=y:
                tipo='rapid' if modo=='G0' else 'cut'
                # Los arcos se discretizan en pequeños segmentos, conservando
                # el número de línea y el estado del láser de la orden original.
                if modo in ('G2','G3') and ('I' in vals or 'J' in vals):
                    cx=x+vals.get('I',0)*unidad; cy=y+vals.get('J',0)*unidad
                    r=math.hypot(x-cx,y-cy)
                    if r>0:
                        a0=math.atan2(y-cy,x-cx); a1=math.atan2(ny-cy,nx-cx)
                        if modo=='G2':
                            while a1>=a0: a1-=2*math.pi
                        else:
                            while a1<=a0: a1+=2*math.pi
                        steps=max(8,min(160,int(abs(a1-a0)*r/1.5)))
                        prev=(x,y)
                        for k in range(1,steps+1):
                            ang=a0+(a1-a0)*k/steps
                            pt=(cx+r*math.cos(ang),cy+r*math.sin(ang))
                            segmentos.append((prev,pt,tipo,numero_linea,laser_on))
                            prev=pt
                    else:
                        segmentos.append(((x,y),(nx,ny),tipo,numero_linea,laser_on))
                else:
                    segmentos.append(((x,y),(nx,ny),tipo,numero_linea,laser_on))
                x,y=nx,ny
        return segmentos

    def wheelEvent(self, event):
        factor=1.15 if event.angleDelta().y()>0 else 1/1.15
        self.zoom=max(0.25,min(8.0,self.zoom*factor)); self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging=True; self._last_mouse=event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor); event.accept(); return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging and self._last_mouse is not None:
            self.pan += event.position()-self._last_mouse
            self._last_mouse=event.position(); self.update(); event.accept(); return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button()==Qt.MouseButton.LeftButton and self._dragging:
            self._dragging=False; self._last_mouse=None
            self.setCursor(Qt.CursorShape.OpenHandCursor); event.accept(); return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(),QColor('#07121d'))
        # Zona de dibujo. Las cotas se colocan junto al contorno real de la PCB.
        plot = self.rect().adjusted(38, 20, -14, -32)
        p.setPen(QPen(QColor('#20364a'), 1))
        p.drawRect(plot)
        if not self.segmentos:
            p.setPen(QColor('#8ea2b8'))
            p.drawText(plot, Qt.AlignmentFlag.AlignCenter, 'Sin movimientos XY para dibujar')
            return
        xs=[v for seg in self.segmentos for pt in seg[:2] for v in [pt[0]]]
        ys=[pt[1] for seg in self.segmentos for pt in seg[:2] for v in [pt[1]]]
        minx,maxx=min(xs),max(xs); miny,maxy=min(ys),max(ys)
        dx=max(maxx-minx,0.01); dy=max(maxy-miny,0.01)
        scale=min(plot.width()/dx,plot.height()/dy)*0.88*self.zoom
        ox=plot.center().x()-(minx+maxx)*scale/2
        oy=plot.center().y()+(miny+maxy)*scale/2
        def mappt(pt): return QPointF(ox+pt[0]*scale+self.pan.x(),oy-pt[1]*scale+self.pan.y())

        # Cuadrícula milimétrica con reglas exteriores: X abajo en rojo, Y a la izquierda en turquesa.
        # Las coordenadas de las reglas corresponden a las coordenadas reales del G-code.
        visible_x0 = (plot.left() - ox - self.pan.x()) / scale
        visible_x1 = (plot.right() - ox - self.pan.x()) / scale
        visible_y0 = (oy + self.pan.y() - plot.bottom()) / scale
        visible_y1 = (oy + self.pan.y() - plot.top()) / scale
        gx0, gx1 = math.floor(visible_x0), math.ceil(visible_x1)
        gy0, gy1 = math.floor(visible_y0), math.ceil(visible_y1)

        p.save()
        p.setClipRect(plot)
        # Líneas secundarias cada milímetro; principales cada diez milímetros.
        paso = 1 if scale >= 5 else (5 if scale >= 1 else 10)
        for gx in range((gx0 // paso) * paso, gx1 + 1, paso):
            px = mappt((gx, 0)).x()
            mayor = (gx % 10 == 0)
            p.setPen(QPen(QColor('#31516a' if mayor else '#1b3043'),
                          1.0 if mayor else 0.55))
            p.drawLine(int(px), plot.top(), int(px), plot.bottom())
        for gy in range((gy0 // paso) * paso, gy1 + 1, paso):
            py = mappt((0, gy)).y()
            mayor = (gy % 10 == 0)
            p.setPen(QPen(QColor('#31516a' if mayor else '#1b3043'),
                          1.0 if mayor else 0.55))
            p.drawLine(plot.left(), int(py), plot.right(), int(py))

        # Ejes de referencia en el cero, como en la fotografía de referencia.
        origen = mappt((0, 0))
        p.setPen(QPen(QColor('#28a99f'), 1.2, Qt.PenStyle.DashLine))
        if plot.top() <= origen.y() <= plot.bottom():
            p.drawLine(plot.left(), int(origen.y()), plot.right(), int(origen.y()))
        p.setPen(QPen(QColor('#28a99f'), 1.2, Qt.PenStyle.DashLine))
        if plot.left() <= origen.x() <= plot.right():
            p.drawLine(int(origen.x()), plot.top(), int(origen.x()), plot.bottom())
        p.restore()

        # Reglas pegadas al dibujo: X debajo del borde inferior de la PCB
        # e Y a la izquierda del borde, como en la imagen de referencia.
        p.setFont(QFont('Arial', 9))
        x_inicio = math.floor(minx / 10) * 10
        x_final = math.ceil(maxx / 10) * 10
        y_inicio = math.floor(miny / 10) * 10
        y_final = math.ceil(maxy / 10) * 10
        borde_inferior = mappt((0, miny)).y()
        borde_izquierdo = mappt((minx, 0)).x()
        for gx in range(x_inicio, x_final + 1, 10):
            px = mappt((gx, miny)).x()
            if plot.left() - 18 <= px <= plot.right() + 18:
                p.setPen(QColor('#42c8bd'))
                p.drawText(int(px) - 13, int(borde_inferior) + 18, str(gx))
        for gy in range(y_inicio, y_final + 1, 10):
            py = mappt((minx, gy)).y()
            if plot.top() - 8 <= py <= plot.bottom() + 8:
                p.setPen(QColor('#42c8bd'))
                p.drawText(int(borde_izquierdo) - 29, int(py) + 4, str(gy))

        # Localiza el avance dentro del movimiento que FluidNC está ejecutando.
        # Los movimientos anteriores se consideran terminados; el movimiento
        # actual se divide en la posición real de la fresa.
        indice_actual = None
        fraccion_actual = 0.0
        if self.linea_actual and self.posicion_real is not None:
            px, py = self.posicion_real[:2]
            mejor_distancia = float('inf')
            for indice, (a, b, tipo, num, laser) in enumerate(self.segmentos):
                if num != self.linea_actual or tipo == 'rapid' or (not laser and not self.compensated):
                    continue
                vx, vy = b[0] - a[0], b[1] - a[1]
                longitud2 = vx * vx + vy * vy
                if longitud2 <= 1e-12:
                    continue
                t = max(0.0, min(1.0, ((px-a[0])*vx + (py-a[1])*vy) / longitud2))
                qx, qy = a[0] + t*vx, a[1] + t*vy
                distancia = math.hypot(px-qx, py-qy)
                if distancia < mejor_distancia:
                    mejor_distancia = distancia
                    indice_actual = indice
                    fraccion_actual = t
            # Si las coordenadas recibidas no están cerca de la trayectoria
            # (por ejemplo, durante un movimiento de aproximación), no pintar
            # prematuramente el tramo de la línea actual.
            if mejor_distancia > max(2.0, min(dx, dy) * 0.02):
                indice_actual = None

        # Trazos de la trayectoria: 1 píxel real de pantalla, sin suavizado.
        # El tramo amarillo se dibuja sobre la misma geometría y con el mismo grosor
        # que la línea base, para evitar que el recorrido quede pastoso.
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        for indice, (a,b,tipo,num,laser) in enumerate(self.segmentos):
            base = mappt(a), mappt(b)
            if tipo == 'rapid':
                p.setPen(QPen(QColor('#8493a5'), 0.9, Qt.PenStyle.DashLine))
                p.drawLine(*base)
                continue
            # Antes de ejecutar, toda la trayectoria de corte del fichero
            # compensado se identifica en verde, aunque el G-code no use M3/M5.
            if self.compensated and not self.linea_actual:
                p.setPen(QPen(QColor('#36d982'), 1.0, Qt.PenStyle.SolidLine))
                p.drawLine(*base)
                continue
            if not laser and not self.compensated:
                p.setPen(QPen(QColor('#36d982' if self.compensated else '#b8c3ce'), 1.0, Qt.PenStyle.SolidLine))
                p.drawLine(*base)
                continue

            ejecutado = self.linea_actual and num < self.linea_actual
            if ejecutado:
                p.setPen(QPen(QColor('#ffd400'), 1.0, Qt.PenStyle.SolidLine))
                p.drawLine(*base)
                continue

            if indice_actual is not None and num == self.linea_actual:
                if indice < indice_actual:
                    p.setPen(QPen(QColor('#ffd400'), 1.0, Qt.PenStyle.SolidLine))
                    p.drawLine(*base)
                    continue
                if indice == indice_actual:
                    punto = (a[0] + (b[0]-a[0])*fraccion_actual,
                             a[1] + (b[1]-a[1])*fraccion_actual)
                    p.setPen(QPen(QColor('#36d982' if self.compensated else '#b8c3ce'), 1.0, Qt.PenStyle.SolidLine))
                    p.drawLine(*base)
                    p.setPen(QPen(QColor('#ffd400'), 1.0, Qt.PenStyle.SolidLine))
                    p.drawLine(mappt(a), mappt(punto))
                    continue
            p.setPen(QPen(QColor('#36d982' if self.compensated else '#b8c3ce'), 1.0, Qt.PenStyle.SolidLine))
            p.drawLine(*base)

        p.setPen(QColor('#9db2c8')); p.setFont(QFont('Arial',8))
        p.drawText(plot.adjusted(4,4,-4,-4),Qt.AlignmentFlag.AlignBottom|Qt.AlignmentFlag.AlignRight,f'Zoom {self.zoom:.1f}x')




class QDoubleSpinBoxSinDecimales(QDoubleSpinBox):
    """Muestra valores redondeados sin alterar la precisión interna."""
    def textFromValue(self, value):
        return str(int(round(value)))


class MapaPalpado(QWidget):
    """Mapa XY: cada punto cambia de color al recibir su medición Z."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.cfg = {}
        self.results = []
        self.total = 0
        self.setMinimumSize(360, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_data(self, cfg, results, total):
        self.cfg = dict(cfg)
        self.results = list(results)
        self.total = int(total or 0)
        self.update()

    def _color(self, z, values):
        if not values:
            return QColor('#596575')
        lo, hi = min(values), max(values)
        t = 0.5 if abs(hi-lo) < 1e-9 else (z-lo)/(hi-lo)
        stops = [(0.0, (35,105,220)), (0.5, (30,190,190)), (1.0, (245,185,55))]
        if t <= .5:
            a,b,u=stops[0],stops[1],t*2
        else:
            a,b,u=stops[1],stops[2],(t-.5)*2
        return QColor(*(round(a[1][i]*(1-u)+b[1][i]*u) for i in range(3)))

    def paintEvent(self, event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor('#171d27'))
        if not self.cfg:
            p.setPen(QColor('#aab7c7')); p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, 'Carga un G-code y configura las dimensiones de la PCB')
            return
        cfg=self.cfg
        margin=42; area=self.rect().adjusted(margin,margin,-margin,-margin)
        bx0=float(cfg.get('boardOriginX',0)); by0=float(cfg.get('boardOriginY',0))
        bw0=float(cfg.get('boardSizeX',1)); bh0=float(cfg.get('boardSizeY',1))
        scale=min(area.width()/max(bw0,1e-6), area.height()/max(bh0,1e-6))
        w=bw0*scale; h=bh0*scale
        left=area.center().x()-w/2; top=area.center().y()-h/2
        def mapx(x): return left+(float(x)-bx0)*scale
        def mapy(y): return top+h-(float(y)-by0)*scale
        # PCB física: rectángulo azul.
        p.setPen(QPen(QColor('#2588e8'),2)); p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(int(left),int(top),int(w),int(h))
        # Área real del dibujo: rectángulo verde.
        dx=float(cfg.get('originX',bx0)); dy=float(cfg.get('originY',by0))
        dw=float(cfg.get('sizeX',bw0))
        dh=float(cfg.get('sizeY',bh0))
        rx=mapx(dx); ry=mapy(dy+dh); rw=dw*scale; rh=dh*scale
        p.setPen(QPen(QColor('#35c879'),2)); p.drawRect(int(rx),int(ry),int(rw),int(rh))
        vals=[float(r.get('z',0)) for r in self.results if isinstance(r,dict) and 'z' in r]
        nx=int(cfg.get('countX',2)); ny=int(cfg.get('countY',2))
        sample_w=float(cfg.get('sizeX',dw)); sample_h=float(cfg.get('sizeY',dh))
        spacing=min(sample_w*scale/max(nx-1,1), sample_h*scale/max(ny-1,1))
        radius=max(4,min(11,int(spacing*.28)))
        n=0
        for row in range(ny):
            cols=range(nx) if row%2==0 else range(nx-1,-1,-1)
            for col in cols:
                x=dx+sample_w*col/(nx-1) if nx>1 else dx+sample_w/2
                y=dy+sample_h*row/(ny-1) if ny>1 else dy+sample_h/2
                # Indicador visual simple: pendientes vacíos en gris,
                # puntos medidos rellenos en amarillo uniforme.
                if n < len(self.results):
                    p.setPen(QPen(QColor('#ffd400'), 1.5))
                    p.setBrush(QColor('#ffd400'))
                else:
                    p.setPen(QPen(QColor('#aab4c0'), 1.5))
                    p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(QPointF(mapx(x),mapy(y)),radius,radius)
                n+=1
        p.setPen(QColor('#9fb1c5')); p.setFont(QFont('Arial',8))
        p.drawText(8,16,f'Puntos medidos: {len(self.results)} / {self.total or nx*ny}')
        p.drawText(8,self.height()-9,f'PCB {bw0:.2f} × {bh0:.2f} mm   |   Dibujo {dw:.2f} × {dh:.2f} mm')


def generar_gcode_compensado(lineas, resultados, config, profundidad_corte):
    """Aplica al G-code el algoritmo de mapa de alturas de G-PCB 1.0.5.

    Se conserva intacto el palpado de AUTOLEVELER. Esta función solo procesa
    el G-code: G1 se segmenta a 1 mm, G2/G3 del plano XY se linealizan y G0
    se mantiene sin segmentar, corrigiendo su punto final. La corrección Z se
    obtiene por interpolación bilineal y los puntos exteriores se limitan al
    borde del mapa, igual que en el programa de referencia.
    """
    import bisect

    if not lineas or not resultados:
        raise ValueError("Falta el G-code original o la matriz de alturas.")

    nx, ny = int(config["countX"]), int(config["countY"])
    if nx < 2 or ny < 2 or len(resultados) != nx * ny:
        raise ValueError(f"La matriz está incompleta: hay {len(resultados)} de {nx*ny} puntos.")

    xs = sorted({round(float(r["x"]), 5) for r in resultados})
    ys = sorted({round(float(r["y"]), 5) for r in resultados})
    if len(xs) != nx or len(ys) != ny:
        raise ValueError("Las coordenadas de la matriz no coinciden con la configuración del muestreo.")
    grid = {}
    for r in resultados:
        key = (round(float(r["x"]), 5), round(float(r["y"]), 5))
        if key in grid:
            raise ValueError("La matriz contiene coordenadas duplicadas.")
        grid[key] = float(r["z"])
    if len(grid) != nx * ny:
        raise ValueError("No se han recibido todos los valores de altura.")

    def interpolar(x, y):
        nonlocal points_outside_map
        # Mismo criterio de G-PCB: limitar al borde, sin extrapolar.
        if x < xs[0] - 0.01 or x > xs[-1] + 0.01 or y < ys[0] - 0.01 or y > ys[-1] + 0.01:
            points_outside_map += 1
        fx = min(max((x - xs[0]) / ((xs[-1] - xs[0]) / (nx - 1)), 0.0), nx - 1)
        fy = min(max((y - ys[0]) / ((ys[-1] - ys[0]) / (ny - 1)), 0.0), ny - 1)
        ix = min(int(math.floor(fx)), nx - 2)
        iy = min(int(math.floor(fy)), ny - 2)
        tx, ty = fx - ix, fy - iy
        x0, x1 = xs[ix], xs[ix + 1]
        y0, y1 = ys[iy], ys[iy + 1]
        z00, z01 = grid[(x0, y0)], grid[(x1, y0)]
        z10, z11 = grid[(x0, y1)], grid[(x1, y1)]
        bottom = z00 + (z01 - z00) * tx
        top = z10 + (z11 - z10) * tx
        return bottom + (top - bottom) * ty

    word_re = re.compile(r"([A-Za-z])\s*([-+]?(?:\d+\.?\d*|\.\d+))")
    motion_codes = (0, 1, 2, 3)
    axis_consuming_non_modal = (10, 28, 30, 28.1, 30.1, 92, 92.1, 92.2, 92.3)
    segment_length = 1.0
    output = [
        "; G-code compensado por AUTOLEVELER PCB V1.83",
        f"; Profundidad de corte detectada/configurada: {float(profundidad_corte):.3f} mm",
        "; Algoritmo de mapa de alturas adaptado de G-PCB 1.0.5",
        "; G1 segmentado a maximo 1 mm; G2/G3 XY convertidos a G1; G0 sin segmentar",
        "; El G-code original se conserva sin cambios",
    ]

    # Estado modal y posiciones, en mm y coordenadas de trabajo.
    units = "G21"
    absolute = True
    arc_absolute = False
    plane = 17
    motion = 0
    nan = float("nan")
    pos = {"x": nan, "y": nan, "z": nan}
    out = {"x": nan, "y": nan, "z": nan}
    generated_segments = 0
    moves_compensated = 0
    arcs_linearized = 0
    warnings = set()
    points_outside_map = 0
    initial_z_zero_inserted = False

    def scale():
        return 25.4 if units == "G20" else 1.0

    def fmt(mm):
        value = float(f"{mm / scale():.5f}" if units == "G20" else f"{mm:.4f}")
        if abs(value) < 0.0000005:
            value = 0.0
        return f"{value:g}"

    def strip_comments(line):
        code, comment, depth = "", "", 0
        i = 0
        while i < len(line):
            ch = line[i]
            if depth == 0 and ch == ';':
                comment += line[i:]
                break
            if ch == '(':
                depth += 1
            if depth > 0:
                comment += ch
            else:
                code += ch
            if ch == ')' and depth > 0:
                depth -= 1
            i += 1
        return code.strip(), comment.strip()

    def emit_move(motion_word, target, axes, prefix, suffix, comment):
        words_out = list(prefix) + [motion_word]
        for axis in ("x", "y", "z"):
            if not axes[axis] or not math.isfinite(target[axis]):
                continue
            if absolute:
                words_out.append(axis.upper() + fmt(target[axis]))
            else:
                delta = target[axis] - out[axis]
                words_out.append(axis.upper() + fmt(delta))
        words_out.extend(suffix)
        if comment:
            words_out.append(comment)
        output.append(" ".join(words_out))
        for axis in ("x", "y", "z"):
            if axes[axis] and math.isfinite(target[axis]):
                out[axis] = target[axis]

    def linearize_arc(start, end, words, clockwise):
        def get(letter):
            found = next((w for w in words if w[0] == letter), None)
            return found[1] * scale() if found else None
        i_val, j_val, r_val = get("I"), get("J"), get("R")
        if i_val is not None or j_val is not None:
            cx = i_val if arc_absolute and i_val is not None else start["x"] + (i_val or 0.0)
            cy = j_val if arc_absolute and j_val is not None else start["y"] + (j_val or 0.0)
            if arc_absolute:
                if i_val is None: cx = start["x"]
                if j_val is None: cy = start["y"]
        elif r_val is not None:
            dx, dy = end["x"] - start["x"], end["y"] - start["y"]
            d = math.hypot(dx, dy)
            if d == 0:
                return None
            radius = abs(r_val)
            h2 = radius * radius - d * d / 4.0
            h = math.sqrt(h2) if h2 > 0 else 0.0
            sign = -1 if clockwise else 1
            if r_val < 0: sign = -sign
            mx, my = start["x"] + dx / 2.0, start["y"] + dy / 2.0
            cx = mx - sign * h * dy / d
            cy = my + sign * h * dx / d
        else:
            return None

        radius = math.hypot(start["x"] - cx, start["y"] - cy)
        if not radius > 0:
            return None
        a0 = math.atan2(start["y"] - cy, start["x"] - cx)
        a1 = math.atan2(end["y"] - cy, end["x"] - cx)
        sweep = a1 - a0
        if clockwise:
            if sweep >= -1e-9: sweep -= 2 * math.pi
        elif sweep <= 1e-9:
            sweep += 2 * math.pi
        arc_length = abs(sweep) * radius
        count = max(1, math.ceil(arc_length / segment_length), math.ceil(abs(sweep) / (math.pi / 18)))
        start_z = start["z"] if math.isfinite(start["z"]) else end["z"]
        dz = end["z"] - start_z
        points = []
        for n in range(1, count + 1):
            t = n / count
            if n == count:
                points.append(dict(end))
                break
            angle = a0 + sweep * t
            points.append({"x": cx + radius * math.cos(angle), "y": cy + radius * math.sin(angle), "z": start_z + dz * t})
        return points

    for original_line in lineas:
        code, comment = strip_comments(str(original_line))
        if not code or code.startswith("%"):
            output.append(str(original_line))
            continue
        words = [(m.group(1).upper(), float(m.group(2)), m.group(0).upper().replace(" ", "")) for m in word_re.finditer(code)]
        g_words = [w for w in words if w[0] == "G"]
        g_values = [round(w[1] * 10) / 10 for w in g_words]

        for g in g_values:
            if g == 20: units = "G20"
            elif g == 21: units = "G21"
            elif g == 90: absolute = True
            elif g == 91: absolute = False
            elif g == 90.1: arc_absolute = True
            elif g == 91.1: arc_absolute = False
            elif g in (17, 18, 19): plane = g
            elif g in motion_codes: motion = g
            elif g == 80 or (38 <= g < 39): motion = None

        axis_words = [w for w in words if w[0] in ("X", "Y", "Z")]
        has_axis = bool(axis_words)
        is_probe = any(38 <= g < 39 for g in g_values)
        is_machine_coords = 53 in g_values
        is_non_modal_axis = any(g in axis_consuming_non_modal for g in g_values)
        if not has_axis:
            output.append(str(original_line))
            continue
        if is_probe or is_machine_coords or is_non_modal_axis:
            output.append(str(original_line))
            pos.update({"x": nan, "y": nan, "z": nan})
            out.update({"x": nan, "y": nan, "z": nan})
            if is_non_modal_axis and any(g in (92, 10) for g in g_values):
                warnings.add("El programa cambia offsets de trabajo (G10/G92); la compensación posterior presupone que las nuevas coordenadas coinciden con el mapa.")
            continue
        if motion is None:
            output.append(str(original_line))
            continue

        has_motion_word = any(g in motion_codes for g in g_values)
        def with_motion_word(line):
            return line if has_motion_word else f"G{motion} {line.strip()}"

        start = dict(pos)
        target = dict(pos)
        specified = {"x": False, "y": False, "z": False}
        for letter, value, raw_word in axis_words:
            axis = letter.lower()
            specified[axis] = True
            mm = value * scale()
            target[axis] = mm if absolute else start[axis] + mm

        prefix = [w[2] for w in g_words if round(w[1] * 10) / 10 not in motion_codes]
        suffix = [w[2] for w in words if w[0] not in "GXYZIJKRN" and not (w[0] == "P" and motion in (2, 3))]
        xy_known = all(math.isfinite(v) for v in (start["x"], start["y"], target["x"], target["y"]))
        if not xy_known or not math.isfinite(target["z"]):
            output.append(with_motion_word(str(original_line)))
            for axis in ("x", "y", "z"):
                if specified[axis]:
                    out[axis] = target[axis] if absolute else out[axis] + (target[axis] - start[axis])
            pos = target

            # Tras el primer posicionamiento rápido XY, recuperar automáticamente
            # la referencia Z0 antes de comenzar los movimientos compensados.
            is_first_xy_rapid = (
                not initial_z_zero_inserted
                and motion == 0
                and (specified["x"] or specified["y"])
                and not specified["z"]
            )
            if is_first_xy_rapid:
                if absolute:
                    output.append("G0 Z0")
                else:
                    # Z0 debe ser una coordenada absoluta incluso si el archivo
                    # original trabaja en G91; después se restaura el modo relativo.
                    output.append("G90 G0 Z0")
                    output.append("G91")
                pos["z"] = 0.0
                out["z"] = 0.0
                initial_z_zero_inserted = True
            continue

        is_arc = motion in (2, 3)
        if is_arc and plane != 17:
            warnings.add("Los arcos fuera del plano XY (G18/G19) no se compensan.")
            output.append(with_motion_word(str(original_line)))
            for axis in ("x", "y", "z"):
                out[axis] = target[axis] if absolute else out[axis] + (target[axis] - start[axis])
            pos = target
            continue
        if not absolute and not all(math.isfinite(out[a]) for a in ("x", "y", "z")):
            warnings.add("Los movimientos relativos G91 posteriores a un arco no interpretable se dejan sin compensar.")
            output.append(with_motion_word(str(original_line)))
            pos = target
            continue

        segment_points = []
        if is_arc:
            arc = linearize_arc(start, target, words, motion == 2)
            if arc is None:
                warnings.add("Un arco con parámetros no válidos se ha dejado sin modificar.")
                output.append(with_motion_word(str(original_line)))
                out.update({"x": nan, "y": nan, "z": nan})
                pos = target
                continue
            if any(w[0] == "P" and w[1] > 1 for w in words):
                warnings.add("Los arcos de varias vueltas (P) no están soportados.")
            arcs_linearized += 1
            segment_points.extend(arc)
        elif motion == 1:
            dx, dy = target["x"] - start["x"], target["y"] - start["y"]
            dz = target["z"] - start["z"] if math.isfinite(start["z"]) else 0.0
            length_xy = math.hypot(dx, dy)
            count = max(1, math.ceil(length_xy / segment_length - 1e-9))
            for i in range(1, count + 1):
                t = i / count
                segment_points.append({
                    "x": start["x"] + dx * t,
                    "y": start["y"] + dy * t,
                    "z": start["z"] + dz * t if math.isfinite(start["z"]) else target["z"],
                })
        else:
            segment_points.append(dict(target))

        motion_word = "G1" if is_arc else f"G{int(motion)}"
        for index, point in enumerate(segment_points):
            compensated = dict(point)
            compensated["z"] = point["z"] + interpolar(point["x"], point["y"])
            first = index == 0
            full_axes = {
                "x": is_arc or motion == 1 or specified["x"],
                "y": is_arc or motion == 1 or specified["y"],
                "z": True,
            }
            emit_move(motion_word, compensated, full_axes, prefix if first else [], suffix if first else [], comment if first else "")
            generated_segments += 1

        # También cubre el caso en que las coordenadas XYZ ya eran conocidas
        # antes del primer posicionamiento rápido XY.
        if (
            not initial_z_zero_inserted
            and motion == 0
            and (specified["x"] or specified["y"])
            and not specified["z"]
        ):
            if absolute:
                output.append("G0 Z0")
            else:
                output.append("G90 G0 Z0")
                output.append("G91")
            pos["z"] = 0.0
            out["z"] = 0.0
            initial_z_zero_inserted = True

        moves_compensated += 1
        pos = target

    if generated_segments == 0:
        raise ValueError("No se encontraron movimientos G0/G1/G2/G3 que compensar.")
    if points_outside_map:
        warnings.add(f"{points_outside_map} punto(s) de la trayectoria están fuera del área muestreada; se utilizó el borde más cercano del mapa.")
    if warnings:
        output.insert(5, "; ADVERTENCIAS: " + " | ".join(sorted(warnings)))
    output.append("; Fin del G-code compensado")
    return "\n".join(output) + "\n", generated_segments




def crear_pdf_primer_muestreo(ruta_pdf, registros, resultados=None):
    """Genera un informe legible del registro original del primer contacto."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
    from xml.sax.saxutils import escape

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TituloInforme", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=19, leading=23, textColor=colors.HexColor("#17365D"), alignment=TA_LEFT, spaceAfter=4*mm))
    styles.add(ParagraphStyle(name="SubtituloInforme", parent=styles["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#526477"), spaceAfter=5*mm))
    styles.add(ParagraphStyle(name="SeccionInforme", parent=styles["Heading2"], fontSize=12, leading=15, textColor=colors.HexColor("#17365D"), spaceBefore=4*mm, spaceAfter=2*mm))
    styles.add(ParagraphStyle(name="Celda", parent=styles["BodyText"], fontSize=7.5, leading=9))
    styles.add(ParagraphStyle(name="CeldaPeq", parent=styles["BodyText"], fontSize=6.5, leading=8))
    styles.add(ParagraphStyle(name="NotaInforme", parent=styles["BodyText"], fontSize=8, leading=11, textColor=colors.HexColor("#404B57")))
    P=lambda x, style="Celda": Paragraph(escape(str(x if x not in (None, "") else "—")).replace("\n","<br/>"), styles[style])
    story=[]
    story.append(Paragraph("AUTOLEVELER PCB · INFORME DEL PRIMER MUESTREO", styles["TituloInforme"]))
    fecha = next((r.get('fecha_hora','') for r in registros if r.get('fecha_hora')), '')
    story.append(Paragraph("Registro de diagnóstico · Datos exportados por AUTOLEVELER · Fecha/hora: "+escape(fecha), styles["SubtituloInforme"]))
    story.append(Paragraph("Z real después de la retirada", styles["SeccionInforme"]))
    story.append(Paragraph("WPos Z es la coordenada de trabajo comunicada por FluidNC después de confirmar Idle. MPos Z se conserva como coordenada de máquina. P1–P5 corresponden a la retirada entre puntos; P6 corresponde a la retirada final.", styles["NotaInforme"]))
    puntos = list(resultados or [])
    orden = [1, 2, 3, 6, 5, 4]
    celdas = []
    for num in orden:
        r = puntos[num-1] if len(puntos) >= num else {}
        wz = r.get("z_retirada_trabajo")
        mz = r.get("z_retirada_maquina")
        etiqueta = "Retirada final" if num == 6 else "Entre puntos"
        celdas.append(Paragraph(
            f"<b>P{num}</b><br/>WPos Z: {float(wz):+.4f} mm<br/>MPos Z: {float(mz):+.4f} mm<br/><font size='7'>{etiqueta}</font>" if wz is not None and mz is not None else f"<b>P{num}</b><br/>Z retirada: —",
            styles["Celda"]))
    grid = Table([[celdas[0],celdas[1],celdas[2]],[celdas[3],celdas[4],celdas[5]]], colWidths=[85*mm]*3, rowHeights=[25*mm,25*mm], hAlign="LEFT")
    grid.setStyle(TableStyle([("GRID",(0,0),(-1,-1),0.6,colors.HexColor("#AAB7C4")),("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#F4F7FA")),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("LEFTPADDING",(0,0),(-1,-1),8),("RIGHTPADDING",(0,0),(-1,-1),8)]))
    story.append(grid)
    story.append(Paragraph("Cómo leer este informe", styles["SeccionInforme"]))
    story.append(Paragraph("Las respuestas entre corchetes angulares o con el prefijo [PRB] se reproducen tal como quedaron registradas. Las columnas MPos, WPos y WCO se muestran por separado. Una celda vacía en el CSV se representa como —; no se ha calculado ni completado ningún dato ausente.", styles["NotaInforme"]))

    story.append(Paragraph("1. Cronología del primer contacto", styles["SeccionInforme"]))
    for idx,r in enumerate(registros,1):
        momento=r.get('momento','')
        story.append(Paragraph(f"<b>{idx}. {escape(momento)}</b> · {escape(r.get('fecha_hora',''))}", styles["BodyText"]))
        raw=r.get('respuesta_original_fluidnc','')
        if raw:
            story.append(Paragraph("<b>Respuesta original de FluidNC:</b> <font name='Courier'>"+escape(raw)+"</font>", styles["NotaInforme"]))
        if r.get('nota'):
            story.append(Paragraph("<b>Nota:</b> "+escape(r.get('nota','')), styles["NotaInforme"]))
        story.append(Spacer(1,2*mm))

    story.append(Paragraph("2. Coordenadas registradas", styles["SeccionInforme"]))
    headers=["Momento","Estado","MPos X","MPos Y","MPos Z","WPos X","WPos Y","WPos Z","WCO X","WCO Y","WCO Z"]
    data=[[P(h) for h in headers]]
    for r in registros:
        data.append([P(r.get('momento','')),P(r.get('estado',''))]+[P(r.get(f'{grp}_{axis}','')) for grp in ('MPos','WPos','WCO') for axis in ('X','Y','Z')])
    t=Table(data, repeatRows=1, colWidths=[60*mm,16*mm]+[18*mm]*9, hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#DCE6F1')),('TEXTCOLOR',(0,0),(-1,0),colors.HexColor('#17365D')),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('GRID',(0,0),(-1,-1),0.35,colors.HexColor('#AAB7C4')),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F4F7FA')]),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    story.append(t)

    story.append(Paragraph("3. Datos del contacto [PRB]", styles["SeccionInforme"]))
    prb=next((r for r in registros if r.get('momento')=='PRIMER_CONTACTO_PRB'),None)
    if prb:
        prbdata=[[P("Dato"),P("Valor")], [P("Respuesta original"),P(prb.get('respuesta_original_fluidnc',''))], [P("PRB X máquina (mm)"),P(prb.get('PRB_X_maquina',''))], [P("PRB Y máquina (mm)"),P(prb.get('PRB_Y_maquina',''))], [P("PRB Z máquina (mm)"),P(prb.get('PRB_Z_maquina',''))], [P("PRB Z trabajo calculada (mm)"),P(prb.get('PRB_Z_trabajo_calculada',''))], [P("Z inicial trabajo"),P(prb.get('Z_inicial_trabajo',''))]]
        pt=Table(prbdata,colWidths=[75*mm,110*mm],hAlign='LEFT')
        pt.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#DCE6F1')),('GRID',(0,0),(-1,-1),0.35,colors.HexColor('#AAB7C4')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F4F7FA')]),('VALIGN',(0,0),(-1,-1),'TOP'),('PADDING',(0,0),(-1,-1),6)]))
        story.append(pt)
    story.append(Spacer(1,4*mm))
    story.append(Paragraph("Observación para el diagnóstico", styles["SeccionInforme"]))
    story.append(Paragraph("Este documento es una presentación de primer_muestreo.csv. No modifica los datos, no sustituye las respuestas originales de FluidNC y no interviene en los movimientos ni en los cálculos del palpado.", styles["NotaInforme"]))

    doc=SimpleDocTemplate(str(ruta_pdf),pagesize=landscape(A4),rightMargin=13*mm,leftMargin=13*mm,topMargin=12*mm,bottomMargin=12*mm,title="AUTOLEVELER PCB - Primer muestreo",author="AUTOLEVELER PCB")
    doc.build(story)


class VentanaPalpado(QDialog):
    """Pantalla de palpado integrada en la HMI PySide6."""
    referencia_z_finalizada = Signal(object)
    def __init__(self, cnc):
        super().__init__(cnc)
        self.cnc = cnc
        self.referencia_z_finalizada.connect(self._al_finalizar_referencia_z)
        # V2.38: conectar la señal real de finalización del trabajador con esta ventana.
        # La señal se emite únicamente al terminar la secuencia final del palpado.
        self.cnc.palpado_finalizado.connect(self._al_finalizar_palpado)
        # Mostrar los controles nativos de minimizar y maximizar/restaurar
        # en la ventana independiente de muestreo. No altera su contenido ni
        # la lógica de palpado.
        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
        )
        self.setWindowTitle("MUESTREO PCB · AUTOLEVELER PCB")
        self.resize(1360, 850)
        self.setMinimumSize(1180, 720)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("PALPADO DE SUPERFICIE PCB")
        title.setStyleSheet("font-size:21px;font-weight:bold;color:#f0c000;")
        self.led = QLabel("●")
        self.led.setStyleSheet("font-size:25px;color:#8994a3;")
        self.led_text = QLabel("SONDA SIN COMPROBAR")
        self.led_text.setStyleSheet("font-size:12px;font-weight:bold;color:#aab3bf;")
        self.machine = QLabel("Máquina: desconectada")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.led)
        header.addWidget(self.led_text)
        header.addSpacing(18)
        header.addWidget(self.machine)
        root.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(14)
        params_box = QGroupBox("PARÁMETROS DE PALPADO")
        form = QFormLayout(params_box)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(12)
        self.fields = {}
        def dbl(key, label, value, minimum=-10000, maximum=10000, decimals=4, suffix=""):
            # Presentación sin decimales; el valor interno conserva cuatro decimales.
            # La profundidad de corte necesita mostrar sus decimales reales
            # (por ejemplo, 0.130 mm). El resto de campos conserva su formato actual.
            w = QDoubleSpinBox() if key == "cutDepth" else QDoubleSpinBoxSinDecimales()
            w.setRange(minimum, maximum); w.setDecimals(decimals); w.setValue(value)
            w.setSuffix(suffix); w.setMinimumWidth(165)
            self.fields[key] = w; form.addRow(label, w)
        def integer(key, label, value):
            w = QSpinBox(); w.setRange(2, 51); w.setValue(value); w.setMinimumWidth(165)
            self.fields[key] = w; form.addRow(label, w)
        # Todos los parámetros se recuperan de QSettings al abrir la ventana.
        # Así no se pierden los cambios al cerrar el diálogo o reiniciar el programa.
        def saved(key, default, cast=float):
            return self.cnc.app_settings.value(f"palpado/{key}", default, type=cast)

        # El origen XY no es un parámetro del programa: lo establece el usuario
        # poniendo FluidNC a cero antes de iniciar. La malla siempre parte de X0 Y0.
        dbl("sizeX", "Tamaño PCB X", saved("sizeX", 100.0), 0.001, 10000)
        dbl("sizeY", "Tamaño PCB Y", saved("sizeY", 80.0), 0.001, 10000)
        self.drawing_info = QLabel("Dibujo G-code: esperando archivo")
        self.drawing_info.setWordWrap(True)
        form.addRow("Área de muestreo", self.drawing_info)
        dbl("spacing", "Separación entre puntos", saved("spacing", 20.0), 1.0, 500.0, 4, " mm")
        dbl("sampleMargin", "Margen adicional X/Y", saved("sampleMargin", 0.0), 0.0, 100.0, 3, " mm")
        self.matrix_info = QLabel("Matriz automática: —")
        self.matrix_info.setWordWrap(True)
        form.addRow("Distribución", self.matrix_info)
        dbl("depth", "G38.2 Z", saved("depth", 10.0), 0.1, 50.0)
        # La pantalla principal analiza el G-code al cargarlo y guarda aquí
        # el primer Z negativo. Esta ventana solo consume la variable compartida.
        profundidad_gcode = getattr(self.cnc, "pc_gcode_cut_depth", None)
        valor_profundidad = profundidad_gcode if profundidad_gcode is not None else 0.13
        dbl("cutDepth", "Profundidad de corte", valor_profundidad, 0.001, 20.0, 3, " mm")
        self.cut_depth_note = QLabel(
            "Leída del G-code al cargarlo" if profundidad_gcode is not None
            else "No se encontró Z negativa; valor inicial 0,130 mm editable"
        )
        self.cut_depth_note.setStyleSheet("color:#aab3bf;font-size:10px;")
        form.addRow("Origen del valor", self.cut_depth_note)
        self.final_z_info = QLabel("Al terminar, Z de trabajo tomará el valor real de retirada medido entre el primer contacto y la posición final confirmada. No se utiliza una distancia fija.")
        self.final_z_info.setWordWrap(True)
        self.final_z_info.setStyleSheet("color:#aab3bf;font-size:10px;")
        form.addRow("Retirada final Z", self.final_z_info)
        dbl("betweenProbeZ", "Subida entre palpados", saved("betweenProbeZ", 2.0), 0.001, 1000)
        dbl("feed", "Velocidad palpado Z", saved("feed", 300.0), 1, 500, 4, "")
        dbl("xyFeed", "Velocidad X/Y entre puntos", saved("xyFeed", 100.0), 1, 5000, 4, " mm/min")
        params_box.setMinimumWidth(350)
        params_box.setMaximumWidth(390)
        body.addWidget(params_box)

        result_box = QGroupBox("MATRIZ / RESULTADOS DE ALTURA (mm)")
        result_layout = QVBoxLayout(result_box)
        self.map_view = MapaPalpado()
        result_layout.addWidget(self.map_view, 3)
        body.addWidget(result_box, 1)
        root.addLayout(body, 1)

        # Coordenadas de diagnóstico en solo lectura. Se muestran directamente
        # desde los informes de estado de FluidNC, sin escribir offsets ni tocar
        # los datos del muestreo o el G-code.
        coords_box = QGroupBox("COORDENADAS EN TIEMPO REAL · SOLO LECTURA")
        coords_layout = QGridLayout(coords_box)
        coords_layout.setHorizontalSpacing(18)
        coords_layout.setVerticalSpacing(4)
        coords_layout.addWidget(QLabel("Eje"), 0, 0)
        coords_layout.addWidget(QLabel("Trabajo WPos (mm)"), 0, 1)
        coords_layout.addWidget(QLabel("Máquina MPos (mm)"), 0, 2)
        self.coord_labels = {}
        for row, axis in enumerate(("X", "Y", "Z"), start=1):
            axis_label = QLabel(axis)
            axis_label.setStyleSheet("font-size:14px;font-weight:bold;color:#f0c000;")
            wpos_label = QLabel("—")
            mpos_label = QLabel("—")
            for label in (wpos_label, mpos_label):
                label.setStyleSheet(
                    "font-family:Consolas,monospace;font-size:16px;"
                    "font-weight:bold;color:#e8edf2;"
                )
                label.setMinimumWidth(180)
            coords_layout.addWidget(axis_label, row, 0)
            coords_layout.addWidget(wpos_label, row, 1)
            coords_layout.addWidget(mpos_label, row, 2)
            self.coord_labels[("WPos", axis)] = wpos_label
            self.coord_labels[("MPos", axis)] = mpos_label
        self.coord_status = QLabel(
            "Lectura directa de FluidNC. No modifica posiciones ni parámetros."
        )
        self.coord_status.setStyleSheet("color:#aab3bf;font-size:10px;")
        coords_layout.addWidget(self.coord_status, 4, 0, 1, 3)
        root.addWidget(coords_box)

        self.coord_timer = QTimer(self)
        self.coord_timer.timeout.connect(self.cnc.solicitar_estado_palpado)
        self.coord_timer.start(500)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        root.addWidget(self.progress)
        self.status = QLabel("Listo. Comprueba el cero de trabajo, el recorrido y las alturas Z antes de iniciar.")
        self.status.setWordWrap(True)
        root.addWidget(self.status)

        # El guardado del muestreo es automático al finalizar correctamente.
        self.start_btn = QPushButton("INICIAR MUESTREO")
        self.pause_btn = QPushButton("PAUSAR")
        self.stop_btn = QPushButton("PARAR")
        self.close_btn = QPushButton("CERRAR")
        self.start_btn.setStyleSheet("background:#087b54;color:white;font-size:13px;font-weight:bold;padding:10px 8px;")
        self.pause_btn.setStyleSheet("background:#80651a;color:white;font-size:13px;font-weight:bold;padding:10px 8px;")
        self.stop_btn.setStyleSheet("background:#862c3a;color:white;font-size:13px;font-weight:bold;padding:10px 8px;")
        for button in (self.start_btn, self.pause_btn, self.stop_btn, self.close_btn):
            button.setMinimumHeight(44)
            button.setAutoDefault(False)
            button.setDefault(False)
        self.start_btn.clicked.connect(self.start_probe)
        self.pause_btn.clicked.connect(self.toggle_pause)
        self.stop_btn.clicked.connect(self.stop_probe)
        self.close_btn.clicked.connect(self.close)

        buttons_grid = QGridLayout()
        buttons_grid.setHorizontalSpacing(12)
        buttons_grid.setVerticalSpacing(10)
        buttons_grid.setContentsMargins(0, 0, 0, 0)
        buttons_grid.addWidget(self.start_btn, 0, 0)
        buttons_grid.addWidget(self.pause_btn, 0, 1)
        buttons_grid.addWidget(self.stop_btn, 0, 2)
        buttons_grid.addWidget(self.close_btn, 0, 3)
        for column in range(4):
            buttons_grid.setColumnStretch(column, 1)
        root.addLayout(buttons_grid)

        # Muestreo totalmente automático: no hay autorización manual entre puntos.

        self.close_after_stop = False
        self.completion_prompt_shown = False
        self.auto_activation_done = False
        self.auto_save_done = False
        self._muestreo_archivos_ok = False
        self._aviso_final_muestreo_mostrado = False
        # V2.35: evita notificar repetidamente el mismo FIN_MUESTREO_OK.
        self.fin_muestreo_notificado = False
        self._conexion_fin_palpado_activa = True
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(250)
        self.pause_btn.setEnabled(False); self.stop_btn.setEnabled(False)
        self.refresh()
        self.preview_table()
        for key, widget in self.fields.items():
            # Guardar cada cambio inmediatamente y actualizar la matriz mostrada.
            widget.valueChanged.connect(
                lambda value, field_key=key: self._guardar_parametro(field_key, value)
            )
            # Asegurar el guardado final al terminar de editar el campo.
            widget.editingFinished.connect(
                lambda field_key=key, field_widget=widget:
                    self._guardar_parametro(field_key, field_widget.value())
            )
            widget.valueChanged.connect(lambda _value: self.preview_table())
        self.setStyleSheet("QDialog{background:#20242b;color:#e5e9ef;font-size:12px;} QLabel{font-size:12px;} QGroupBox{border:1px solid #414955;border-radius:7px;margin-top:11px;padding:12px 8px 8px 8px;font-size:13px;font-weight:bold;} QGroupBox::title{subcontrol-origin:margin;left:10px;padding:0 5px;color:#f0c000;} QDoubleSpinBox,QSpinBox{font-size:13px;min-height:30px;padding:3px 6px;} QTableWidget{background:#171b21;color:#e5e9ef;gridline-color:#414955;font-size:12px;} QHeaderView::section{background:#303640;color:#f0c000;padding:8px;border:1px solid #414955;font-size:12px;} QProgressBar{min-height:20px;font-size:12px;} QPushButton{font-size:12px;padding:10px 16px;min-height:22px;}")


    def _guardar_parametro(self, key, value):
        # La profundidad se inicializa desde la variable calculada al cargar
        # el G-code. No se guarda como preferencia para no ocultar el nuevo valor
        # cuando el usuario cargue otro programa. Los demás parámetros sí persisten.
        if key == "cutDepth":
            self.cut_depth_note.setText("Profundidad editable para este trabajo")
            return
        self.cnc.app_settings.setValue(f"palpado/{key}", value)
        self.cnc.app_settings.sync()

    def closeEvent(self, event):
        # Último guardado al cerrar la ventana, incluso si el usuario no pulsa INICIAR.
        for key, widget in self.fields.items():
            self._guardar_parametro(key, widget.value())
        self.cnc.app_settings.sync()
        super().closeEvent(event)

    def _limites_dibujo_gcode(self):
        lineas = getattr(self.cnc, "pc_gcode_lines", [])
        if not lineas:
            return None
        # Se reutiliza el mismo intérprete XY que alimenta la vista previa del G-code.
        plot = VistaPreviaGCode()
        segmentos = plot._interpretar("\n".join(lineas))
        # Para delimitar el dibujo se priorizan los trazos de trabajo (no los G0
        # de posicionamiento). Si el programa solo contiene rápidos, se usan todos.
        trazos = [seg for seg in segmentos if seg[2] != "rapid"]
        usados = trazos if trazos else segmentos
        puntos = [pt for seg in usados for pt in seg[:2]]
        if not puntos:
            return None
        xs=[pt[0] for pt in puntos]; ys=[pt[1] for pt in puntos]
        minx,maxx=min(xs),max(xs); miny,maxy=min(ys),max(ys)
        if maxx-minx < 0.001 or maxy-miny < 0.001:
            raise ValueError("El dibujo G-code no tiene dimensiones XY suficientes para crear una matriz de muestreo.")
        return minx,miny,maxx,maxy

    def config(self):
        # originX/originY son SIEMPRE el cero de trabajo que establece el usuario.
        # Los límites XY del G-code solo aportan ancho/alto; nunca desplazan el origen.
        cfg = {k: w.value() for k, w in self.fields.items() if k != "cutDepth"}
        # Máquina a cero = programa a cero. No leer ni restaurar antiguos
        # offsets de origen guardados en versiones anteriores.
        cfg["originX"] = 0.0
        cfg["originY"] = 0.0
        cfg["boardOriginX"], cfg["boardOriginY"] = 0.0, 0.0
        cfg["boardSizeX"], cfg["boardSizeY"] = cfg["sizeX"], cfg["sizeY"]
        limites = self._limites_dibujo_gcode()
        cfg["drawingSizeX"] = cfg["sizeX"]
        cfg["drawingSizeY"] = cfg["sizeY"]
        if limites:
            minx, miny, maxx, maxy = limites
            dw, dh = maxx - minx, maxy - miny
            cfg["drawingSizeX"], cfg["drawingSizeY"] = dw, dh
            margen = cfg.get("sampleMargin", 0.0)
            # La malla parte SIEMPRE del cero de trabajo del usuario y debe
            # alcanzar la coordenada máxima del G-code más el margen.
            cfg["sizeX"], cfg["sizeY"] = maxx - cfg["originX"] + margen, maxy - cfg["originY"] + margen
            cfg["drawingMinX"], cfg["drawingMinY"] = minx, miny
            cfg["drawingMaxX"], cfg["drawingMaxY"] = maxx, maxy
        spacing = cfg["spacing"]
        cfg["countX"] = max(2, math.ceil(cfg["sizeX"] / spacing) + 1)
        cfg["countY"] = max(2, math.ceil(cfg["sizeY"] / spacing) + 1)
        return cfg

    def preview_table(self):
        try:
            cfg = self.config()
        except Exception as exc:
            self.matrix_info.setText(str(exc))
            self.map_view.set_data({}, [], 0)
            return
        nx = int(cfg['countX']); ny = int(cfg['countY'])
        if nx > 51 or ny > 51:
            self.matrix_info.setText(f"Matriz calculada: {nx} × {ny}. Aumenta la separación para limitarla a 51 puntos por eje.")
            self.progress.setRange(0, 100); self.progress.setValue(0)
            self.map_view.set_data({}, [], 0); return
        dx,dy,area_x,area_y=cfg['originX'],cfg['originY'],cfg['sizeX'],cfg['sizeY']
        dw,dh=cfg.get('drawingSizeX', area_x),cfg.get('drawingSizeY', area_y)
        margen=cfg.get('sampleMargin', 0.0)
        self.drawing_info.setText(
            f"Dibujo: {dw:.3f} × {dh:.3f} mm · Inicio de muestreo: X{dx:.3f} Y{dy:.3f} · "
            f"Área: {area_x:.3f} × {area_y:.3f} mm (margen {margen:.1f} mm)"
            if self.cnc.pc_gcode_lines else "Dibujo G-code: esperando archivo")
        self.matrix_info.setText(f"{nx} × {ny} = {nx*ny} puntos · primer punto X{dx:.3f} Y{dy:.3f} · paso aprox. {area_x/(nx-1):.1f} × {area_y/(ny-1):.1f} mm")
        self.progress.setRange(0, nx * ny); self.progress.setValue(0)
        self.map_view.set_data(cfg, [], nx * ny)

    def start_probe(self):
        # V3.69: la primera acción del botón verde es comprobar WPos XYZ.
        # No se muestra la ventana preparatoria anterior; si las coordenadas
        # están a cero, se continúa con el flujo habitual de muestreo.
        self.completion_prompt_shown = False
        self.auto_save_done = False
        self.auto_activation_done = False
        self._muestreo_archivos_ok = False
        self._aviso_final_muestreo_mostrado = False
        self.fin_muestreo_notificado = False
        config_actual = self.config()
        for key, widget in self.fields.items():
            self._guardar_parametro(key, widget.value())
        self.cnc.app_settings.sync()
        self._comprobar_cero_con_estado_fresco(config_actual)

    def _comprobar_cero_con_estado_fresco(self, config_actual):
        marca_anterior = self.cnc.ultima_coordenada_status_time
        self.cnc.enviar_consulta_estado()
        espera = {"ticks": 0}

        def comprobar_lectura_fresca():
            espera["ticks"] += 1
            marca = self.cnc.ultima_coordenada_status_time
            wpos = self.cnc.ultima_wpos
            nueva = (marca is not None and (marca_anterior is None or marca > marca_anterior)
                     and time.monotonic() - marca <= 1.5)
            if nueva and wpos is not None and len(wpos) >= 3:
                self._evaluar_coordenadas_muestreo(config_actual, wpos, marca)
                return
            if espera["ticks"] >= 20:
                QMessageBox.warning(self, "Coordenadas no disponibles",
                    "FluidNC no ha proporcionado una lectura realtime nueva de X, Y y Z.\n"
                    "El muestreo no se ha iniciado. Vuelve a intentarlo.")
                return
            if not getattr(self.cnc, "status_query_pending", False):
                self.cnc.enviar_consulta_estado()
            QTimer.singleShot(150, comprobar_lectura_fresca)

        QTimer.singleShot(150, comprobar_lectura_fresca)

    def _evaluar_coordenadas_muestreo(self, config_actual, wpos, timestamp):
        if timestamp is None or time.monotonic() - timestamp > 1.5 or len(wpos) < 3:
            QMessageBox.warning(self, "Coordenadas no disponibles",
                "La lectura de X, Y y Z no es reciente. El muestreo no se ha iniciado.")
            return
        try:
            xyz = [float(v) for v in wpos[:3]]
        except (ValueError, TypeError):
            QMessageBox.warning(self, "Coordenadas inválidas", "No se pudieron interpretar X, Y y Z.")
            return
        if not all(math.isfinite(v) for v in xyz):
            QMessageBox.warning(self, "Coordenadas inválidas", "La lectura de X, Y o Z no es válida.")
            return
        if any(abs(v) > 0.005 for v in xyz):
            pregunta = QMessageBox(self)
            pregunta.setWindowTitle("Coordenadas fuera de cero")
            pregunta.setIcon(QMessageBox.Icon.Warning)
            pregunta.setText("Las coordenadas no están a cero")
            pregunta.setInformativeText(
                f"X: {xyz[0]:+.3f}\nY: {xyz[1]:+.3f}\nZ: {xyz[2]:+.3f}\n\n"
                "¿Desea poner X, Y y Z a cero antes de iniciar el muestreo?\n"
                "Esta operación redefine el cero de trabajo en la posición actual; no mueve los ejes.")
            poner_cero = pregunta.addButton("PONER X/Y/Z A CERO", QMessageBox.ButtonRole.AcceptRole)
            cancelar = pregunta.addButton("CANCELAR", QMessageBox.ButtonRole.RejectRole)
            pregunta.setDefaultButton(cancelar)
            pregunta.exec()
            if pregunta.clickedButton() is not poner_cero:
                return
            if self.cnc.machine_state != "Idle":
                QMessageBox.warning(self, "Máquina ocupada", "FluidNC debe estar en Idle para poner X/Y/Z a cero.")
                return
            if self.cnc.zero_pending_axis or self.cnc.zero_verify_pending:
                QMessageBox.warning(self, "Puesta a cero en curso", "Espera a que termine la verificación de la puesta a cero anterior.")
                return
            try:
                self.cnc.actualizar_indicador_cero_verificado(False)
                self.cnc.zero_pending_axis = "XYZ"
                self.cnc.zero_verify_started_at = time.monotonic()
                self.cnc.zero_wait_message_shown = False
                self.cnc.escribir_serie(b"G10 L20 P0 X0 Y0 Z0\n")
                if self.cnc.serial_port:
                    self.cnc.serial_port.flush()
            except Exception as exc:
                self.cnc.zero_pending_axis = None
                QMessageBox.warning(self, "Error al poner a cero", str(exc))
                return
            espera = {"ticks": 0}
            def comprobar_cero_y_continuar():
                espera["ticks"] += 1
                coords = self.cnc.ultima_wpos
                tcoords = self.cnc.ultima_coordenada_status_time
                confirmado = (bool(self.cnc.zero_verified) and coords is not None and
                    tcoords is not None and time.monotonic()-tcoords <= 2 and
                    len(coords) >= 3 and all(abs(float(v)) <= 0.005 for v in coords[:3]) and
                    self.cnc.machine_state == "Idle" and not self.cnc.zero_verify_pending)
                if confirmado:
                    self._continuar_inicio_palpado(config_actual)
                elif espera["ticks"] >= 40:
                    QMessageBox.warning(self, "Cero no verificado",
                        "FluidNC no confirmó X/Y/Z a cero. El muestreo no se ha iniciado.")
                else:
                    QTimer.singleShot(250, comprobar_cero_y_continuar)
            QTimer.singleShot(250, comprobar_cero_y_continuar)
            return
        self._continuar_inicio_palpado(config_actual)

    def _continuar_inicio_palpado(self, config_actual):
        # Validaciones previas al comienzo real del palpado, tras la comprobación
        # de WPos XYZ (y, si procede, la puesta a cero confirmada).
        if not self.cnc.pc_gcode_lines:
            QMessageBox.warning(self, "Falta el G-code", "Carga el G-code para calcular el área real del dibujo antes del muestreo.")
            return
        if (config_actual.get("drawingMinX", config_actual["originX"]) < config_actual["originX"] - 1e-4 or
            config_actual.get("drawingMinY", config_actual["originY"]) < config_actual["originY"] - 1e-4):
            QMessageBox.warning(self, "Dibujo antes del cero", "Hay coordenadas del dibujo a la izquierda o por debajo del cero de trabajo. El muestreo empieza en X0 Y0 y no puede cubrir esas zonas. Revisa el cero de trabajo o el origen del G-code.")
            return
        self.preview_table()
        result = self.cnc.iniciar_palpado(config_actual)
        if not result.get('ok'):
            QMessageBox.warning(self, "No se inicia el palpado", result.get('error', 'Error desconocido'))
            return
        self.auto_activation_done = False
        self.cnc.pc_gcode_execution_blocked = True

    def toggle_pause(self):
        if not self.cnc.probe_active: return
        if not self.cnc.probe_paused:
            self.cnc.pausar_palpado()
            self.pause_btn.setText("REANUDAR")
            self.status.setText("PAUSA solicitada a FluidNC.")
        else:
            self.cnc.reanudar_palpado()
            self.pause_btn.setText("PAUSAR")
            self.status.setText("Reanudando palpado…")

    def stop_probe(self):
        # Al detener, esperar a que termine el trabajador y cerrar esta pantalla.
        # El progreso y los puntos se limpian para que el siguiente palpado empiece de cero.
        self.close_after_stop = True
        self.cnc.detener_palpado()
        self.status.setText("Parada solicitada. Esperando a que finalice la parada…")
        self.stop_btn.setEnabled(False)

    def refresh(self):
        active = self.cnc.probe_active
        if self.close_after_stop and not active:
            with self.cnc.probe_state_lock:
                self.cnc.probe_state_data = {
                    "running": False, "done": 0, "total": 0,
                    "results": [], "message": "Listo para un nuevo palpado"
                }
            self.map_view.set_data({}, [], 0)
            self.progress.setRange(0, 100)
            self.progress.setValue(0)
            self.close_after_stop = False
            self.close()
            return
        # Pintar las últimas coordenadas comunicadas por FluidNC. Son datos
        # de solo lectura; nunca se reutilizan para ordenar movimientos.
        for coordinate_name in ("WPos", "MPos"):
            values = getattr(self.cnc, f"ultima_{coordinate_name.lower()}", None)
            for index, axis in enumerate(("X", "Y", "Z")):
                label = self.coord_labels[(coordinate_name, axis)]
                if values is not None and len(values) > index:
                    display_value = float(values[index])
                    label.setText(f"{display_value:+.3f}")
                else:
                    label.setText("—")
        # V2.56: el indicador de Z de trabajo refleja la confirmación real
        # de FluidNC, sin intervenir en el estado ni en la habilitación de RUN.
        z_status = self.cnc.probe_state_data.get("z_reference_status", "idle")
        z_label = self.coord_labels[("WPos", "Z")]
        if z_status == "success":
            z_label.setStyleSheet(
                "font-family:Consolas,monospace;font-size:16px;"
                "font-weight:bold;color:#f0c000;"
            )
        elif z_status == "error":
            z_label.setStyleSheet(
                "font-family:Consolas,monospace;font-size:16px;"
                "font-weight:bold;color:#ff4040;"
            )
        else:
            z_label.setStyleSheet(
                "font-family:Consolas,monospace;font-size:16px;"
                "font-weight:bold;color:#e8edf2;"
            )
        age = getattr(self.cnc, "ultima_coordenada_status_time", None)
        if age is not None:
            elapsed = max(0.0, time.monotonic() - age)
            self.coord_status.setText(
                f"Lectura directa de FluidNC · actualización hace {elapsed:.1f} s · solo lectura"
            )
        else:
            self.coord_status.setText("Esperando coordenadas de FluidNC…")

        if self.cnc.serial_port and self.cnc.serial_port.is_open:
            if not self.cnc.pines_estado_conocido:
                self.led.setStyleSheet("font-size:22px;color:#8994a3;")
                self.led_text.setText("SONDA SIN DATOS")
            elif self.cnc.probe_pin_active:
                self.led.setStyleSheet("font-size:22px;color:#ff555f;")
                self.led_text.setText("SONDA ACTIVADA")
            else:
                self.led.setStyleSheet("font-size:22px;color:#8994a3;")
                self.led_text.setText("SONDA LIBRE")
            self.machine.setText("Máquina: " + self.cnc.machine_state)
        else:
            self.led.setStyleSheet("font-size:22px;color:#8994a3;")
            self.led_text.setText("SONDA SIN CONEXIÓN")
            self.machine.setText("Máquina: desconectada")
        with self.cnc.probe_state_lock:
            data = dict(self.cnc.probe_state_data)
            results = [dict(item) for item in data.get('results', [])]
        total = data.get('total', len(results))
        done = data.get('done', len(results))
        self.map_view.set_data(self.config(), results, total)
        self.progress.setRange(0, max(1, total)); self.progress.setValue(min(done, total))
        if data.get('message'):
            mensaje_estado = str(data['message'])
            self.status.setText("Palpado terminado" if mensaje_estado == "FIN_MUESTREO_OK" else mensaje_estado)
        # V2.38: la finalización real se procesa mediante la señal Qt
        # palpado_finalizado, conectada en __init__. No se dispara el envío
        # de ficheros de prueba ni se busca un texto antiguo en este refresco.
        for widget in self.fields.values():
            widget.setEnabled(not active)
        if not active:
            self.start_btn.setEnabled(bool(self.cnc.serial_port and self.cnc.serial_port.is_open))
            self.pause_btn.setEnabled(False); self.pause_btn.setText("PAUSAR")
            self.stop_btn.setEnabled(False)
        else:
            self.start_btn.setEnabled(False); self.pause_btn.setEnabled(True); self.stop_btn.setEnabled(True)

    def _al_finalizar_palpado(self, estado_final):
        """Recibe la instantánea final del trabajador y guarda los registros reales."""
        data = dict(estado_final or {})
        results = [dict(item) for item in data.get("results", [])]
        mensaje_final = str(data.get("message", "")).strip()

        # Único criterio: el trabajador publica FIN_MUESTREO_OK solo después
        # de completar el palpado y regresar a la posición final confirmada.
        if mensaje_final != "FIN_MUESTREO_OK":
            self.status.setText(mensaje_final or "Muestreo detenido sin confirmación de finalización")
            return

        # Consumir la señal de finalización una sola vez para esta ventana.
        # Desconectar aquí evita que una ventana ya finalizada vuelva a procesar
        # futuras señales del CNC si permanece viva tras cerrarse.
        if self.fin_muestreo_notificado:
            _logger.warning("Se ignoró una señal FIN_MUESTREO_OK duplicada en la ventana de palpado")
            return
        self.fin_muestreo_notificado = True
        self._desconectar_fin_palpado()
        self.completion_prompt_shown = True
        # Se elimina la ventana independiente de resumen/copiar resultados.
        # Los cuatro ficheros y la confirmación de guardado se mantienen.
        self.status.setText("Palpado terminado · guardando resultados…")
        if not self.auto_save_done:
            self.auto_save_done = True
            guardado_ok = self.guardar_muestreo(
                automatico=True, resultados=results, estado=data
            )
            self._muestreo_archivos_ok = bool(guardado_ok)
            if guardado_ok:
                self.status.setText("Palpado terminado · ficheros de diagnóstico guardados")
            else:
                self.status.setText("ERROR: no se han podido guardar los ficheros. Consulta errores.log.")

        if not self.auto_activation_done:
            self.auto_activation_done = True
            self.generar_y_activar_automaticamente(results)

    def _mostrar_resumen_z_maquina(self, estado, resultados):
        """Muestra un resumen breve y copiable de las lecturas reales MPos Z."""
        lineas = ["AUTOLEVELER PCB - RESUMEN DE Z DE MÁQUINA", ""]
        lineas.append("Punto | Antes de retirar | Después de retirar | Diferencia")
        lineas.append("-----------------------------------------------------------")
        for numero, punto in enumerate(resultados, start=1):
            antes = punto.get("mpos_z_antes_retirada")
            despues = punto.get("mpos_z_despues_retirada")
            delta = punto.get("mpos_z_diferencia_retirada")
            if antes is None or despues is None or delta is None:
                lineas.append(f"P{numero} | sin dato | sin dato | sin dato")
            else:
                sufijo = " (corrección + retirada final)" if numero == 6 else ""
                lineas.append(
                    f"P{numero} | {float(antes):+.4f} mm | "
                    f"{float(despues):+.4f} mm | {float(delta):+.4f} mm{sufijo}"
                )
        z_regreso = estado.get("mpos_z_regreso_origen")
        lineas.extend(["", f"Z máquina al regresar al origen: "
                       f"{float(z_regreso):+.4f} mm" if z_regreso is not None
                       else "Z máquina al regresar al origen: sin dato"])
        texto = "\n".join(lineas)

        dialog = QDialog(self)
        dialog.setWindowTitle("Resumen de Z de máquina")
        dialog.setMinimumWidth(650)
        layout = QVBoxLayout(dialog)
        encabezado = QLabel("RESULTADOS DEL MUESTREO · MPos Z")
        encabezado.setStyleSheet("font-size:15px;font-weight:bold;color:#f0c000;")
        layout.addWidget(encabezado)
        contenido = QPlainTextEdit()
        contenido.setReadOnly(True)
        contenido.setPlainText(texto)
        contenido.setMinimumHeight(220)
        layout.addWidget(contenido)
        botones = QHBoxLayout()
        copiar = QPushButton("COPIAR RESULTADOS")
        cerrar = QPushButton("CERRAR")
        copiar.clicked.connect(lambda: QApplication.clipboard().setText(texto))
        cerrar.clicked.connect(dialog.accept)
        botones.addWidget(copiar)
        botones.addWidget(cerrar)
        layout.addLayout(botones)
        dialog.setStyleSheet(
            "QDialog{background:#20242b;color:#e5e9ef;}"
            "QPlainTextEdit{background:#171b21;color:#e5e9ef;border:1px solid #414955;"
            "font-family:Consolas,monospace;font-size:12px;}"
            "QPushButton{background:#20364e;color:white;border:1px solid #3b5875;"
            "border-radius:8px;padding:9px 14px;font-weight:bold;}"
            "QPushButton:hover{background:#2a4965;}"
        )
        dialog.exec()

    def guardar_muestreo(self, automatico=False, resultados=None, estado=None):
        """Guarda automáticamente los resultados y sus tres registros auxiliares."""
        if estado is None:
            with self.cnc.probe_state_lock:
                data = dict(self.cnc.probe_state_data)
        else:
            # Utiliza la misma instantánea que confirmó el final; no vuelve a
            # consultar el estado ni depende del texto del mensaje.
            data = dict(estado)
        results = [dict(item) for item in (resultados if resultados is not None else data.get("results", []))]
        # La finalización ya se ha autorizado por el mensaje explícito del trabajador.
        # No repetir comprobaciones de total/done/longitud que puedan bloquear el guardado.
        try:
            marca_tiempo = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            # Los resultados se guardan siempre junto al ejecutable, dentro de
            # una carpeta propia. Al ejecutar desde Python, se usa la carpeta
            # del proyecto (la misma ubicación base que _LOG_DIR).
            carpeta_salida = self.cnc.carpeta_muestreos
            carpeta_salida.mkdir(parents=True, exist_ok=True)
            if not carpeta_salida.is_dir():
                raise OSError(f"No se pudo crear la carpeta de destino: {carpeta_salida}")
            base = f"Muestreo_{marca_tiempo}"
            ruta = str(carpeta_salida / f"{base}.csv")
            campos = ["Punto", "X_trabajo_mm", "Y_trabajo_mm", "Z_relativa_mm", "Z_contacto_trabajo_mm", "X_maquina_mm", "Y_maquina_mm", "Z_maquina_mm", "MPos_Z_antes_retirada_mm", "MPos_Z_despues_retirada_mm", "MPos_Z_diferencia_retirada_mm", "Z_retirada_trabajo_mm", "Z_retirada_maquina_mm", "Estado_retirada", "Momento_retirada"]
            with open(ruta, "w", newline="", encoding="utf-8-sig") as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=campos, delimiter=";")
                escritor.writeheader()
                for numero, punto in enumerate(results, start=1):
                    escritor.writerow({
                        "Punto": numero,
                        "X_trabajo_mm": f"{float(punto.get('x', 0)):.4f}",
                        "Y_trabajo_mm": f"{float(punto.get('y', 0)):.4f}",
                        "Z_relativa_mm": f"{float(punto.get('z', 0)):.4f}",
                        "Z_contacto_trabajo_mm": f"{float(punto.get('contact_z', 0)):.4f}",
                        "X_maquina_mm": f"{float(punto.get('machine_x', 0)):.4f}",
                        "Y_maquina_mm": f"{float(punto.get('machine_y', 0)):.4f}",
                        "Z_maquina_mm": f"{float(punto.get('machine_z', 0)):.4f}",
                        "MPos_Z_antes_retirada_mm": "" if punto.get("mpos_z_antes_retirada") is None else f"{float(punto['mpos_z_antes_retirada']):.4f}",
                        "MPos_Z_despues_retirada_mm": "" if punto.get("mpos_z_despues_retirada") is None else f"{float(punto['mpos_z_despues_retirada']):.4f}",
                        "MPos_Z_diferencia_retirada_mm": "" if punto.get("mpos_z_diferencia_retirada") is None else f"{float(punto['mpos_z_diferencia_retirada']):.4f}",
                        "Z_retirada_trabajo_mm": "" if punto.get("z_retirada_trabajo") is None else f"{float(punto['z_retirada_trabajo']):.4f}",
                        "Z_retirada_maquina_mm": "" if punto.get("z_retirada_maquina") is None else f"{float(punto['z_retirada_maquina']):.4f}",
                        "Estado_retirada": punto.get("estado_retirada", ""),
                        "Momento_retirada": punto.get("momento_retirada", ""),
                    })
            # Exportación complementaria: cronología de estados FluidNC y contactos PRB.
            # Se crea junto al CSV de puntos, sin modificar el archivo de resultados original.
            with self.cnc.probe_state_lock:
                eventos = [dict(item) for item in self.cnc.probe_diagnostic_events]
            ruta_diag = str(pathlib.Path(ruta).with_name(base + "_diagnostico.csv"))
            campos_diag = [
                "fecha_hora", "timestamp_unix", "evento", "punto", "estado_fluidnc", "edad_estado_s",
                "WPos_X", "WPos_Y", "WPos_Z", "MPos_X", "MPos_Y", "MPos_Z",
                "WCO_X", "WCO_Y", "WCO_Z", "PRB_MPos_X", "PRB_MPos_Y", "PRB_MPos_Z",
                "WCO_inicio_X", "WCO_inicio_Y", "WCO_inicio_Z", "Z_inicial_trabajo_mm", "nota",
            ]
            with open(ruta_diag, "w", newline="", encoding="utf-8-sig") as archivo_diag:
                escritor_diag = csv.DictWriter(archivo_diag, fieldnames=campos_diag, delimiter=";")
                escritor_diag.writeheader()
                escritor_diag.writerows(eventos)

            # Tercer CSV adicional: cronología detallada del primer muestreo.
            # No interviene en los movimientos ni en los cálculos del palpado.
            with self.cnc.probe_state_lock:
                primer_registros = [dict(item) for item in self.cnc.primer_muestreo_records]
            ruta_primer = str(pathlib.Path(ruta).with_name(base + "_primer_muestreo.csv"))
            campos_primer = [
                "fecha_hora", "momento", "punto",
                "respuesta_original_fluidnc", "estado",
                "WPos_X", "WPos_Y", "WPos_Z",
                "MPos_X", "MPos_Y", "MPos_Z",
                "WCO_X", "WCO_Y", "WCO_Z",
                "PRB_X_maquina", "PRB_Y_maquina", "PRB_Z_maquina",
                "PRB_Z_trabajo_calculada", "Z_inicial_trabajo",
                "nota"
            ]
            with open(ruta_primer, "w", newline="", encoding="utf-8-sig") as archivo_primer:
                escritor_primer = csv.DictWriter(archivo_primer, fieldnames=campos_primer, delimiter=";")
                escritor_primer.writeheader()
                escritor_primer.writerows(primer_registros)

            # Informe PDF legible para revisar el primer contacto sin abrir el CSV.
            ruta_pdf_primer = str(pathlib.Path(ruta).with_name(base + "_primer_muestreo.pdf"))
            crear_pdf_primer_muestreo(ruta_pdf_primer, primer_registros, results)

            # Los ficheros de diagnóstico se conservan; se omite el aviso antiguo de guardado.
            return True
        except Exception as exc:
            _logger.exception("Error guardando los datos del muestreo")
            QMessageBox.critical(self, "Error al guardar", f"No se pudieron guardar todos los ficheros del muestreo:\n{exc}\n\nCarpeta: {pathlib.Path(_LOG_DIR).resolve() / 'Muestreos'}")
            return False

    def generar_y_activar_automaticamente(self, resultados):
        """Genera el fichero Apcb y pregunta antes de transferirlo a la pantalla principal."""
        self._transferencia_ok = False
        bloqueo_previo = bool(getattr(self.cnc, "pc_gcode_execution_blocked", False))
        self.cnc.pc_gcode_execution_blocked = True
        self.cnc.actualizar_habilitacion()
        origen = getattr(self.cnc, "pc_gcode_source_path", None) or getattr(self.cnc, "pc_gcode_path", None)
        lineas_originales = list(getattr(self.cnc, "pc_gcode_source_lines", []) or [])
        if not origen or not pathlib.Path(origen).is_file() or not lineas_originales:
            self.status.setText("ERROR: no se encuentra el G-code original. No se ha transferido ningún fichero.")
            self.cnc.pc_gcode_execution_blocked = bloqueo_previo
            self.cnc.actualizar_habilitacion()
            return

        origen_path = pathlib.Path(origen)
        destino_path = origen_path.with_name(f"Apcb_{origen_path.stem}{origen_path.suffix}")
        temporal_path = destino_path.with_name(destino_path.name + ".tmp")
        try:
            contenido, segmentos = generar_gcode_compensado(
                lineas_originales, resultados, self.config(), self.fields["cutDepth"].value()
            )
            if not contenido.strip():
                raise ValueError("El generador ha devuelto un G-code vacío.")
            if destino_path.resolve() == origen_path.resolve():
                raise ValueError("La ruta de salida coincide con el G-code original.")

            temporal_path.write_text(contenido, encoding="utf-8", newline="\n")
            contenido_verificado = temporal_path.read_text(encoding="utf-8-sig", errors="strict")
            lineas_verificadas = contenido_verificado.splitlines()
            if len(lineas_verificadas) < 2 or not any("G-code compensado" in x for x in lineas_verificadas[:5]):
                raise ValueError("El fichero temporal no supera la comprobación del G-code compensado.")
            os.replace(str(temporal_path), str(destino_path))

            # Verificar el fichero definitivo antes de ofrecer su transferencia.
            contenido_final = destino_path.read_text(encoding="utf-8-sig", errors="strict")
            lineas_finales = contenido_final.splitlines()
            if len(lineas_finales) < 2 or not any("G-code compensado" in x for x in lineas_finales[:5]):
                raise ValueError("No se pudo verificar el fichero compensado definitivo.")

            self.status.setText(
                f"Palpado terminado. Fichero compensado creado: {destino_path.name}. "
                "Esperando confirmación para pasarlo a la pantalla principal."
            )
            dialogo = DialogoTransferenciaGcode(destino_path.name, self)
            if dialogo.exec() == QDialog.DialogCode.Accepted:
                # Cerrar la ventana completa de muestreo solo si la activación
                # del G-code compensado en la pantalla principal ha terminado bien.
                if self.activar_gcode_compensado(destino_path, contenido_final, lineas_finales, segmentos):
                    self._transferencia_ok = True
            else:
                # No se cambia el programa mostrado: el original permanece como estaba.
                self.cnc.pc_gcode_execution_blocked = bloqueo_previo
                self.cnc.actualizar_habilitacion()
                self.status.setText(
                    f"El fichero compensado {destino_path.name} se ha guardado, pero NO se ha pasado "
                    "a la pantalla principal. El programa original permanece activo."
                )
                self.cnc.aviso.setText(
                    f"Muestreo terminado. Compensado guardado sin transferir: {destino_path.name}."
                )

            # Última operación: la referencia Z se aplica en un hilo de trabajo.
            # Así el bucle de eventos de Qt sigue leyendo el puerto serie y puede
            # entregar el ACK de FluidNC; esperar aquí bloquearía el lector serie.
            self.aplicar_referencia_z_diferida()
        except Exception as exc:
            try:
                if temporal_path.exists():
                    temporal_path.unlink()
            except Exception:
                pass
            _logger.exception("Error generando el G-code compensado")
            self.cnc.pc_gcode_execution_blocked = bloqueo_previo
            self.cnc.actualizar_habilitacion()
            self.status.setText(f"ERROR al generar el G-code compensado: {exc}. No se ha transferido.")
            QMessageBox.critical(
                self, "No se ha generado el G-code compensado",
                f"No se ha podido generar y verificar el fichero.\n\n{exc}\n\n"
                "El programa original no se ha sustituido."
            )

    def aplicar_referencia_z_diferida(self):
        """Inicia en segundo plano la asignación y verificación final de WPos Z."""
        if getattr(self, "_referencia_z_thread", None) is not None and self._referencia_z_thread.is_alive():
            return
        # Vaciar ACK antiguos y habilitar temporalmente su entrega al trabajador.
        for cola in (self.cnc.probe_reply_queue,):
            while True:
                try:
                    cola.get_nowait()
                except queue.Empty:
                    break
        self.cnc.z_reference_command_active = True
        self.status.setText("Aplicando y verificando la nueva referencia Z con FluidNC…")
        self._referencia_z_thread = threading.Thread(
            target=self._trabajador_aplicar_referencia_z_diferida,
            daemon=True,
            name="AplicarReferenciaZFinal",
        )
        self._referencia_z_thread.start()

    def _trabajador_aplicar_referencia_z_diferida(self):
        """Trabajo serie bloqueante; nunca toca widgets desde este hilo."""
        resultado = {"ok": False, "valor": None, "error": None}
        try:
            with self.cnc.probe_state_lock:
                delta = self.cnc.probe_state_data.get("mpos_z_delta")
            if delta is None:
                raise RuntimeError("No existe el resultado medido de retirada Z.")
            valor = abs(float(delta))
            if not (0.0 < valor < 1000.0):
                raise ValueError(f"El resultado de retirada Z no es válido: {valor:+.4f} mm")
            if not self.cnc.serial_port or not self.cnc.serial_port.is_open:
                raise RuntimeError("FluidNC no está conectado para asignar la referencia Z.")

            self.cnc._registrar_evento_diagnostico(
                "ENVIO_REFERENCIA_Z_DIFERIDA",
                nota=f"Enviando G10 L20 P0 Z{valor:.4f} desde hilo de trabajo"
            )
            # El lector serie de la interfaz permanece activo mientras este hilo
            # espera el ACK; no se bloquea el bucle de eventos de Qt.
            self.cnc._enviar_y_esperar_palpado(f"G10 L20 P0 Z{valor:.4f}", 12)
            self.cnc._esperar_posicion_z_palpado(valor, timeout=15.0, tolerancia=0.05)
            with self.cnc.probe_state_lock:
                self.cnc.probe_state_data["z_reference_status"] = "success"
                self.cnc.probe_state_data["z_reference_value"] = valor
            self.cnc.z_visual_lock_value = valor
            mpos_actual = self.cnc.ultima_mpos
            self.cnc.z_visual_lock_mpos = (
                float(mpos_actual[2]) if mpos_actual is not None and len(mpos_actual) > 2 else None
            )
            self.cnc._registrar_evento_diagnostico(
                "REFERENCIA_Z_DIFERIDA_CONFIRMADA",
                nota=f"Aplicada y verificada tras terminar los ficheros; WPos Z={valor:+.4f} mm"
            )
            resultado.update({"ok": True, "valor": valor})
        except Exception as exc:
            _logger.exception("No se pudo aplicar la referencia Z diferida")
            with self.cnc.probe_state_lock:
                self.cnc.probe_state_data["z_reference_status"] = "error"
            resultado["error"] = str(exc)
        finally:
            self.cnc.z_reference_command_active = False
            self.referencia_z_finalizada.emit(resultado)

    def _al_finalizar_referencia_z(self, resultado):
        """Actualiza la interfaz en el hilo principal al acabar la confirmación."""
        if resultado.get("ok"):
            valor = float(resultado["valor"])
            self.cnc.solicitar_estado()
            self.cnc.aviso.setText(
                f"Referencia Z aplicada y confirmada por FluidNC: {valor:+.3f} mm."
            )
            self.status.setText(
                f"Referencia Z aplicada y verificada correctamente: {valor:+.3f} mm."
            )
            if self._muestreo_archivos_ok and not self._aviso_final_muestreo_mostrado:
                self._aviso_final_muestreo_mostrado = True
                MuestreoTerminadoDialog(self).exec()
            if getattr(self, "_transferencia_ok", False):
                self.timer.stop()
                self.close()
        else:
            error = resultado.get("error") or "No se pudo verificar la referencia Z."
            self.status.setText(f"ERROR al aplicar la referencia Z al final: {error}")
            self.cnc.aviso.setText(f"ERROR: no se confirmó la referencia Z final: {error}")
            QMessageBox.critical(
                self, "Error en la referencia Z",
                "Los ficheros ya se han procesado, pero FluidNC no ha confirmado la nueva "
                f"coordenada Z.\n\n{error}\n\nNo ejecutes el G-code."
            )

    def activar_gcode_compensado(self, destino_path, contenido_activo, lineas_activas, segmentos):
        """Activa y redibuja el fichero compensado tras la confirmación expresa del usuario."""
        self.cnc.pc_gcode_execution_blocked = True
        self.cnc.actualizar_habilitacion()
        try:
            self.cnc.pc_gcode_path = str(destino_path)
            self.cnc.pc_gcode_lines = list(lineas_activas)
            self.cnc.pc_gcode_cut_depth = self.cnc._extraer_primera_profundidad_negativa(lineas_activas)
            self.cnc.pc_gcode_compensated = True
            self.cnc.sd_selected = destino_path.name

            # Cargar de nuevo desde el fichero compensado: el preview y RUN quedan vinculados al mismo contenido.
            self.cnc.mostrar_gcode_sd(contenido_activo)
            if self.cnc.pc_gcode_path != str(destino_path) or self.cnc.pc_gcode_lines != list(lineas_activas):
                raise ValueError("La pantalla principal no conserva como activo el fichero compensado.")

            self.cnc.pc_gcode_execution_blocked = False
            self.cnc.actualizar_habilitacion()
            self.status.setText(
                f"G-code compensado pasado a la pantalla principal: {destino_path.name}. "
                f"{segmentos} movimientos procesados. Revisa el dibujo verde antes de pulsar RUN."
            )
            self.cnc.aviso.setText(
                f"G-code COMPENSADO activo: {destino_path.name}. RUN ejecutará este fichero."
            )
            return True
        except Exception as exc:
            _logger.exception("Error activando/redibujando el G-code compensado")
            self.cnc.pc_gcode_compensated = False
            self.cnc.pc_gcode_execution_blocked = True
            self.cnc.actualizar_habilitacion()
            self.status.setText(f"ERROR al pasar el fichero a la pantalla principal: {exc}. RUN bloqueado.")
            QMessageBox.critical(
                self, "No se ha transferido el G-code",
                f"No se ha podido activar y mostrar el fichero compensado.\n\n{exc}\n\n"
                "RUN permanece bloqueado para evitar ejecutar un programa equivocado."
            )
            return False

    def guardar_iso_modificado(self):
        """Genera el G-code compensado y lo guarda con prefijo Apcb_ sin tocar el original."""
        origen = getattr(self.cnc, "pc_gcode_source_path", None) or getattr(self.cnc, "pc_gcode_path", None)
        lineas_originales = getattr(self.cnc, "pc_gcode_source_lines", None) or getattr(self.cnc, "pc_gcode_lines", None)
        if not origen or not pathlib.Path(origen).is_file() or not lineas_originales:
            QMessageBox.warning(self, "Falta el G-code original", "Carga primero el G-code desde el PC. No se ha generado ningún fichero.")
            return
        with self.cnc.probe_state_lock:
            data = dict(self.cnc.probe_state_data)
            resultados = [dict(item) for item in data.get("results", [])]
        total = int(data.get("total", 0) or 0)
        done = int(data.get("done", len(resultados)) or 0)
        if not resultados or total <= 0 or done != total or len(resultados) != total or "Palpado terminado" not in str(data.get("message", "")):
            QMessageBox.warning(self, "Muestreo incompleto", "Primero debe terminar correctamente el muestreo completo.")
            return
        try:
            contenido, segmentos = generar_gcode_compensado(
                lineas_originales, resultados, self.config(), self.fields["cutDepth"].value()
            )
        except Exception as exc:
            QMessageBox.critical(self, "No se puede generar el ISO modificado",
                f"No se ha creado ningún fichero.\n\nMotivo: {exc}\n\nEl G-code original permanece intacto.")
            return
        origen_path = pathlib.Path(origen)
        destino_inicial = origen_path.with_name(f"Apcb_{origen_path.stem}{origen_path.suffix}")
        destino, _ = QFileDialog.getSaveFileName(
            self, "Guardar ISO modificado", str(destino_inicial),
            "Archivos G-code (*.tap *.tab *.nc *.iso *.gcode *.ngc *.cnc *.eia *.min *.mpf *.spf);;Todos los archivos (*.*)"
        )
        if not destino:
            return
        destino_path = pathlib.Path(destino)
        if destino_path.resolve() == origen_path.resolve():
            QMessageBox.warning(self, "Nombre no válido", "No puedes sobrescribir el G-code original. Elige otro nombre para el fichero modificado.")
            return
        try:
            destino_path.write_text(contenido, encoding="utf-8", newline="\n")
        except Exception as exc:
            _logger.exception("Error guardando el ISO compensado")
            QMessageBox.critical(self, "Error al guardar", f"No se pudo guardar el fichero:\n{exc}")
            return
        QMessageBox.information(self, "ISO modificado guardado",
            f"Fichero compensado creado correctamente:\n\n{destino_path}\n\n"
            f"Movimientos lineales generados: {segmentos}\n"
            "El G-code original no se ha modificado.")

    def _desconectar_fin_palpado(self):
        if not getattr(self, "_conexion_fin_palpado_activa", False):
            return
        try:
            self.cnc.palpado_finalizado.disconnect(self._al_finalizar_palpado)
        except (TypeError, RuntimeError):
            pass
        self._conexion_fin_palpado_activa = False

    def closeEvent(self, event):
        # Auditoría V3.98: consolidar el guardado de parámetros y el cierre seguro.
        # Si el palpado sigue activo, no se permite cerrar la ventana.
        if self.cnc.probe_active:
            QMessageBox.warning(self, "Palpado en curso", "Primero pulsa PARAR y espera a que finalice la parada.")
            event.ignore()
            return
        # Guardado final (la rutina duplicada anterior quedaba anulada por este método).
        for key, widget in self.fields.items():
            self._guardar_parametro(key, widget.value())
        self.cnc.app_settings.sync()
        self.timer.stop()
        self.coord_timer.stop()
        self._desconectar_fin_palpado()
        event.accept()

class TrabajadorRSSIFluidNC(QThread):
    """Obtiene wifi/status desde FluidNC en una conexión WebSocket independiente."""
    resultado = Signal(int)

    def __init__(self, ip):
        super().__init__()
        self.ip = ip

    def run(self):
        percent = 0
        ws = None
        try:
            ws = websocket.create_connection(
                f"ws://{self.ip.rstrip('/')}/", timeout=2.5,
                enable_multithread=True, suppress_origin=True
            )
            ws.settimeout(0.45)
            # FluidNC procesa comandos WebSocket delimitados por salto de línea.
            ws.send("$wifi/status\n")
            chunks = []
            # Recibir el informe completo (puede fragmentarse en varios mensajes).
            for _ in range(12):
                try:
                    msg = ws.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                if msg is None:
                    break
                chunks.append(msg.decode(errors="ignore") if isinstance(msg, bytes) else str(msg))
                joined = "\n".join(chunks)
                # El informe FluidNC contiene, por ejemplo, "Signal: 74%".
                match = re.search(r"\bSignal\s*:?\s*(\d{1,3})\s*%", joined, re.IGNORECASE)
                if match:
                    percent = max(0, min(100, int(match.group(1))))
                    break
        except Exception:
            percent = 0
        finally:
            try:
                if ws:
                    ws.close()
            except Exception:
                pass
        self.resultado.emit(percent)


class IndicadorSenalWiFi(QWidget):
    """Barras gráficas de señal WiFi del controlador FluidNC."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.nivel = 0
        self.texto = "-- dBm"
        self.setFixedSize(72, 34)
        self.setToolTip("Intensidad estimada de la señal WiFi del ESP32/FluidNC")

    def set_signal(self, percent):
        self.nivel = max(0, min(100, int(percent)))
        if self.nivel <= 0:
            self.texto = "-- dBm"
        else:
            # Estimación habitual a partir del porcentaje reportado por Windows.
            self.texto = f"{round(-100 + self.nivel * 0.5)} dBm"
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        color = QColor("#35c879" if self.nivel >= 65 else "#f0c000" if self.nivel >= 30 else "#e45b5b")
        heights = (7, 12, 17, 22)
        for i, h in enumerate(heights):
            x = 3 + i * 7
            y = 27 - h
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color if self.nivel >= (i + 1) * 25 else QColor("#505862"))
            painter.drawRoundedRect(x, y, 5, h, 1.5, 1.5)
        painter.setPen(QColor("#e5e9ef"))
        painter.setFont(QFont("Arial", 9, QFont.Weight.DemiBold))
        painter.drawText(34, 22, self.texto)
        painter.end()


class LeknCNC(QMainWindow):
    # Señal Qt: el hilo de palpado avisa a la interfaz al terminar; no dependemos
    # de que un temporizador detecte una bandera compartida.
    palpado_finalizado = Signal(object)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("AUTOLEVELER PCB")
        self.resize(1400, 980)

        self.serial_port = None
        self.connection_mode = "USB"
        # Crear la carpeta de registros al iniciar la aplicación. Así podemos
        # distinguir un problema de permisos/ruta de un fallo en el guardado final.
        self.carpeta_muestreos = pathlib.Path(_LOG_DIR).resolve() / "Muestreos"
        try:
            self.carpeta_muestreos.mkdir(parents=True, exist_ok=True)
            _logger.info("Carpeta de muestreos disponible: %s", self.carpeta_muestreos)
        except Exception:
            _logger.exception("No se pudo crear la carpeta Muestreos al iniciar")
        # Estado exclusivo del palpado: el lector serie existente entrega ACK y [PRB]
        # al trabajador, sin abrir un segundo lector del puerto.
        self.probe_active = False
        # V2.65: también se capturan ACK cuando se aplica la referencia Z final,
        # aunque el trabajador de muestreo ya haya terminado.
        self.z_reference_command_active = False
        self.probe_paused = False
        self.probe_cancel = threading.Event()
        self.probe_reply_queue = queue.Queue()
        self.probe_report_queue = queue.Queue()
        self.probe_io_lock = threading.Lock()
        # Un único bloqueo para TODAS las escrituras al puerto serie.
        # Evita que consultas, jog, consola y muestreo escriban simultáneamente.
        self.serial_write_lock = threading.RLock()
        self.probe_worker = None
        self.probe_pin_active = False
        # El hilo de palpado y el refresco gráfico comparten los resultados.
        # El bloqueo evita leer la lista mientras el trabajador la modifica.
        self.probe_state_lock = threading.RLock()
        self.probe_state_data = {"running": False, "done": 0, "total": 0, "results": [], "completed_successfully": False, "message": "Listo", "z_reference_status": "idle"}
        self.probe_diagnostic_events = []
        self.primer_muestreo_records = []
        self.last_status_snapshot = None
        self.last_status_line = ""
        # Consulta de estado con una sola petición pendiente, como G-PCB.
        self.status_query_pending = False
        self.status_query_sent_at = None
        self.status_query_timeout = 5.0
        self.ultima_wpos = None
        self.ultima_mpos = None
        self.ultima_coordenada_status_time = None
        # V2.62: conservar visualmente la WPos Z recién confirmada tras el
        # muestreo hasta detectar movimiento real del eje Z en coordenadas máquina.
        self.z_visual_lock_value = None
        self.z_visual_lock_mpos = None
        # Referencia visual relativa de máquina: no modifica FluidNC ni los offsets.
        self.referencia_mpos = None
        self.ventana_palpado = None
        # Gestión de archivos de la microSD por los comandos nativos de FluidNC.
        self.sd_mode = None
        self.sd_files = []
        self.sd_buffer = []
        self.sd_selected = None
        self.sd_dialog = None
        self.sd_table = None
        self.sd_status = None
        self.sd_timer = QTimer(self)
        self.sd_timer.setSingleShot(True)
        self.sd_timer.timeout.connect(self.finalizar_operacion_sd)
        self.buffer_serie = ""
        # La consola solo recoge respuestas mientras hay un comando manual pendiente.
        self.consola_comando_pendiente = False
        self.ventana_consola_ampliada = None
        self.timer_consola_ampliada = None
        self.machine_state = "DESCONECTADO"
        self.jog_active = False
        self.keyboard_jog_key = None
        self.keyboard_jog_map = {
            Qt.Key.Key_Left: "X-", Qt.Key.Key_Right: "X+",
            Qt.Key.Key_Up: "Y+", Qt.Key.Key_Down: "Y-",
            Qt.Key.Key_PageUp: "Z+", Qt.Key.Key_PageDown: "Z-",
        }
        self.tecla_velocidad_mantenida = None
        self.timer_repeticion_velocidad = QTimer(self)
        self.timer_repeticion_velocidad.setInterval(180)
        self.timer_repeticion_velocidad.timeout.connect(self._repetir_ajuste_velocidad)
        self.return_zero_active = False
        self.return_zero_seen_jog = False
        self.return_zero_axis = None
        self.jog_buttons = []
        self.continuous_buttons = []
        self.boton_cero = {}
        self.zero_pending_axis = None
        self.zero_verify_pending = None
        self.zero_verify_started_at = None
        self.zero_verified = False
        self.last_wco_update_time = None
        # Poner a cero el origen de trabajo X/Y/Z una sola vez al conectar.
        self.zero_all_on_connect_pending = False
        # Último offset de coordenadas de trabajo comunicado por FluidNC.
        self.last_wco = None
        self.continuous_active = False
        self.continuous_direction = None
        self.continuous_pressed_button = None
        self.continuous_waiting_move = False
        self.continuous_seen_jog = False
        self.continuous_distance_sent = 0.0
        self.reading_settings = False
        self.settings_loaded = False
        self.read_seen = set()
        self.saving_settings = False
        self.save_queue = []
        self.save_waiting_ack = False
        self.save_current_name = ""

        # Estados de entradas recibidos en cada informe normal de FluidNC (Pn:)
        self.pines_estado_conocido = False
        self.emergency_input_active = False
        # Secuencia exclusiva de desbloqueo de alarma ($X -> ok -> ? -> Idle).
        self.alarm_unlock_phase = None
        self.alarm_unlock_checks = 0

        # Supervisión del enlace y contador de conexión
        self.connected_since = None
        self.last_status_time = None
        self.sd_run_pending = False
        self.sd_run_acknowledged = False
        self.pc_gcode_path = None
        self.pc_gcode_lines = []
        # Fuente original preservada para generar siempre desde el G-code sin compensar.
        self.pc_gcode_source_path = None
        self.pc_gcode_source_lines = []
        self.pc_gcode_compensated = False
        self.pc_gcode_execution_blocked = False
        self.pc_gcode_cut_depth = None  # primer Z negativo detectado al cargar el G-code (positivo en mm)
        self.app_settings = QSettings("LEKN", "LEKN_CNC")
        self.gcode_folder = self.app_settings.value(
            "gcode_folder", str(pathlib.Path.home()), type=str
        )
        self.gcode_recent_files = self.app_settings.value("gcode_recent_files", [], type=list)
        if not isinstance(self.gcode_recent_files, list):
            self.gcode_recent_files = []
        self.pc_stream_active = False
        self.pc_stream_waiting = False
        self.pc_stream_paused = False
        self.pc_stream_single_step = False
        self.pc_stream_index = 0
        self.pc_stream_start_pos = None
        self.pc_program_origin_active = False
        # Cancelación controlada del G-code enviado desde el PC:
        # HOLD -> esperar Hold:0 -> RESET -> esperar Idle.
        self.pc_cancel_phase = None
        self.pc_cancel_timer = QTimer(self)
        self.pc_cancel_timer.setSingleShot(True)
        self.pc_cancel_timer.timeout.connect(self.pc_cancel_timeout)
        self.pc_stream_timer = QTimer(self)
        self.pc_stream_timer.setSingleShot(True)
        self.pc_stream_timer.timeout.connect(self.pc_stream_timeout)
        self.latido_on = False

        self.timer_serie = QTimer(self)
        self.timer_serie.timeout.connect(self.leer_serie)
        self.timer_estado = QTimer(self)
        self.timer_estado.timeout.connect(self.solicitar_estado)
        self.timer_supervision = QTimer(self)
        self.timer_supervision.timeout.connect(self.actualizar_supervision)
        self.timer_conexion = QTimer(self)
        self.timer_conexion.setSingleShot(True)
        self.timer_conexion.timeout.connect(self.timeout_conexion_fluidnc)
        # Vigila la apertura del puerto: algunos drivers COM pueden quedarse bloqueados.
        self.timer_apertura_com = QTimer(self)
        self.timer_apertura_com.setSingleShot(True)
        self.timer_apertura_com.timeout.connect(self.timeout_apertura_com)
        self.conexion_pendiente = False
        self.trabajador_conexion = None
        self.timer_guardar = QTimer(self)
        self.timer_guardar.setSingleShot(True)
        self.timer_guardar.timeout.connect(self.guardar_timeout)
        self.timer_lectura = QTimer(self)
        self.timer_lectura.setSingleShot(True)
        self.timer_lectura.timeout.connect(self.lectura_timeout)

        central = QWidget()
        self.setCentralWidget(central)
        principal = QVBoxLayout(central)
        principal.setContentsMargins(12, 12, 12, 12)
        principal.setSpacing(10)

        # Barra superior
        barra = QHBoxLayout()
        titulo = QLabel("MKS TINYBEE CNC")
        titulo.setStyleSheet(
            f"color: {AMARILLO}; font-size: 23px; font-weight: bold;"
        )
        # Selector de comunicación: WiFi y USB permanecen visibles a la vez.
        self.combo_com = QComboBox()
        self.combo_com.setMinimumWidth(150)
        self.combo_com.setMinimumHeight(36)
        self.combo_com.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.radio_wifi = QRadioButton("WIFI · TinyBee")
        self.radio_usb = QRadioButton("PUERTO USB (Serie)")
        self.radio_wifi.setChecked(True)
        self.grupo_comunicacion = QButtonGroup(self)
        self.grupo_comunicacion.setExclusive(True)
        self.grupo_comunicacion.addButton(self.radio_wifi)
        self.grupo_comunicacion.addButton(self.radio_usb)
        ip_guardada = self.app_settings.value("fluidnc_ip", "192.168.1.10", type=str)
        self.edit_ip = QLineEdit(ip_guardada)
        self.edit_ip.editingFinished.connect(self.guardar_ip_fluidnc)
        self.edit_ip.setMinimumWidth(180)
        self.edit_ip.setMinimumHeight(36)
        self.edit_ip.setPlaceholderText("Dirección IP de FluidNC")
        self.boton_actualizar_puertos = QPushButton("↻")
        self.boton_actualizar_puertos.setFixedSize(38, 36)
        self.boton_actualizar_puertos.setToolTip("Buscar de nuevo los puertos COM")
        self.boton_actualizar_puertos.clicked.connect(self.actualizar_puertos)
        self.boton_conectar = QPushButton("CONECTAR")
        self.boton_conectar.setFixedSize(142, 42)
        self.boton_conectar.clicked.connect(self.conectar_usb)
        self._poner_estado_boton_conectar("CONECTAR")
        self.boton_soft_reset = QPushButton("SOFT RESET")
        self.boton_soft_reset.setFixedSize(142, 34)
        self.boton_soft_reset.setToolTip("Envía Ctrl+X (0x18) directamente a FluidNC. Siempre disponible.")
        self.boton_soft_reset.setStyleSheet(
            "QPushButton { background:#b66a16; color:white; border:1px solid #e5a34c; "
            "border-radius:7px; font-weight:bold; padding:5px; }"
            "QPushButton:enabled:hover { background:#d17d20; }"
        )
        self.boton_soft_reset.clicked.connect(self.soft_reset)
        self.boton_quitar_alarma = QPushButton("QUITAR ALARMA")
        self.boton_quitar_alarma.setFixedSize(142, 34)
        self.boton_quitar_alarma.setToolTip(
            "Envía $X a FluidNC para desbloquear la alarma. No reanuda el trabajo ni mueve los ejes."
        )
        self.boton_quitar_alarma.setStyleSheet(self.estilo_boton_quitar_alarma(False))
        self.boton_quitar_alarma.clicked.connect(self.quitar_alarma)
        self.boton_palpado = QPushButton("MUESTREAR PCB")
        self.boton_palpado.setMinimumHeight(42)
        self.boton_palpado.setToolTip("Medir la superficie de la PCB con la sonda. Se activa al conectar con FluidNC y cargar un G-code")
        # Icono 3x3: líneas conectan los círculos por sus bordes, sin atravesarlos.
        # Se reserva espacio a la derecha del icono para aumentar la separación del texto.
        icono_muestreo = QPixmap(120, 120)
        icono_muestreo.fill(Qt.GlobalColor.transparent)
        pintor_muestreo = QPainter(icono_muestreo)
        pintor_muestreo.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen_malla = QPen(QColor("#dce5ed"), 1.5)
        pen_malla.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen_malla.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        pintor_muestreo.setPen(pen_malla)
        xs = (12, 48, 84)
        ys = (22, 60, 98)
        radio = 12.0
        # Líneas horizontales y verticales, segmentadas para tocar solo el borde de cada círculo.
        for y in ys:
            for i in range(2):
                pintor_muestreo.drawLine(QPointF(xs[i] + radio, y), QPointF(xs[i+1] - radio, y))
        for x in xs:
            for i in range(2):
                pintor_muestreo.drawLine(QPointF(x, ys[i] + radio), QPointF(x, ys[i+1] - radio))
        pintor_muestreo.setBrush(QColor("#D49A00"))
        for x in xs:
            for y in ys:
                pintor_muestreo.drawEllipse(QPointF(x, y), radio, radio)
        pintor_muestreo.end()
        # Icono decorativo: conservar el color ocre también cuando el botón está desactivado.
        icono_q = QIcon()
        icono_q.addPixmap(icono_muestreo, QIcon.Mode.Normal, QIcon.State.Off)
        icono_q.addPixmap(icono_muestreo, QIcon.Mode.Disabled, QIcon.State.Off)
        icono_q.addPixmap(icono_muestreo, QIcon.Mode.Active, QIcon.State.Off)
        icono_q.addPixmap(icono_muestreo, QIcon.Mode.Selected, QIcon.State.Off)
        self.boton_palpado.setIcon(icono_q)
        self.boton_palpado.setIconSize(QSize(48, 48))
        self.boton_palpado.setStyleSheet(
            "QPushButton { background:#174D3B; color:white; "
            "border:1px solid #28664F; border-radius:5px; font-weight:bold; "
            "padding-left:0px; padding-right:52px; }"
            "QPushButton:disabled { background:#174D3B; color:#d7e7df; "
            "border:1px solid #28664F; }"
            "QPushButton:enabled { background:#174D3B; color:white; "
            "border:1px solid #28664F; }"
            "QPushButton:enabled:hover { background:#20664E; border:2px solid #ffffff; }"
        )
        self.boton_palpado.clicked.connect(self.abrir_ventana_palpado)
        self.boton_palpado.setEnabled(False)

        self.indicador_usb = QLabel("USB: DESCONECTADO")
        self.indicador_usb.setFixedWidth(150)
        self.indicador_usb.setMinimumHeight(24)
        self.indicador_usb.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 800;")
        self.indicador_fluid = QLabel("FLUIDNC: ---")
        self.indicador_fluid.setFixedWidth(175)
        self.indicador_fluid.setMinimumHeight(24)
        self.indicador_fluid.setStyleSheet(f"color: {ROJO};")

        # Indicador de latido: se muestra en la franja inferior de estado.
        self.indicador_latido = QLabel("●")
        self.indicador_latido.setFixedSize(24, 28)
        self.indicador_latido.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.indicador_latido.setStyleSheet(
            f"color: {ROJO}; font-size: 20px; font-weight: bold;"
        )

        # Franja compacta de comunicación: ocupa el hueco original sin
        # aumentar la altura ni desplazar los paneles inferiores.
        panel_comunicacion = QFrame()
        panel_comunicacion.setObjectName("panelComunicacionCompacto")
        panel_comunicacion.setFixedHeight(58)
        panel_comunicacion.setStyleSheet(
            "QFrame#panelComunicacionCompacto { background:#20242b; "
            "border:1px solid #414955; border-radius:7px; }"
        )
        comunicacion = QHBoxLayout(panel_comunicacion)
        comunicacion.setContentsMargins(10, 5, 10, 5)
        comunicacion.setSpacing(0)

        # Los radio botones funcionan como LED de selección exclusiva.
        estilo_led = (
            "QRadioButton { color:#e5e9ef; font-weight:bold; "
            "spacing:0px; margin:0px; padding:0px; }"
            "QRadioButton::indicator { width:13px; height:13px; border-radius:7px; "
            "margin:0px; padding:0px; "
            "border:2px solid #778391; background:#252a31; }"
            "QRadioButton::indicator:checked { background:#35c879; "
            "border:2px solid #8fffc0; }"
        )
        # Los selectores quedan como LED circulares junto a su campo.
        # Se eliminan las etiquetas redundantes "IP:" y "Puerto:".
        self.radio_wifi.setText("")
        self.radio_usb.setText("")
        self.radio_wifi.setStyleSheet(estilo_led)
        self.radio_usb.setStyleSheet(estilo_led)
        self.radio_wifi.setToolTip("")
        self.radio_usb.setToolTip("")
        self.radio_wifi.setWhatsThis("")
        self.radio_usb.setWhatsThis("")

        self.edit_ip.setFixedHeight(34)
        self.edit_ip.setMinimumWidth(150)
        self.edit_ip.setMaximumWidth(190)
        self.edit_ip.setStyleSheet(
            f"QLineEdit {{ background:#20242b; color:{TEXTO}; "
            f"border:1px solid {BORDE}; border-radius:4px; padding:4px 7px; "
            "font-size:15px; font-weight:600; }}"
        )

        self.combo_com.setFixedHeight(34)
        self.combo_com.setMinimumWidth(115)
        self.combo_com.setMaximumWidth(175)
        self.combo_com.setStyleSheet(
            self.combo_com.styleSheet() + " QComboBox { font-size:15px; font-weight:600; }"
        )
        self.boton_actualizar_puertos.setFixedSize(32, 32)
        self.boton_conectar.setFixedSize(122, 36)
        self.boton_quitar_alarma.setFixedSize(130, 34)

        # Cabecera integrada: título y controles de conexión en una sola línea.
        titulo.setFixedWidth(205)
        titulo.setStyleSheet(
            f"background: transparent; color: {AMARILLO}; "
            "font-size: 19px; font-weight: bold;"
        )
        comunicacion.addWidget(titulo)
        comunicacion.addSpacing(8)

        # Cada LED queda inmediatamente junto al campo que selecciona:
        # LED WiFi + dirección IP; LED COM + selector de puerto.
        # QRadioButton conserva márgenes internos del estilo Qt aunque no tenga texto.
        # Los anulamos y fijamos una caja compacta para que el LED quede junto a su campo.
        # Cada selector y su campo forman un grupo compacto e inseparable.
        # 20 px de ancho dejan espacio suficiente para el indicador circular completo.
        self.radio_wifi.setFixedSize(20, 34)
        self.radio_usb.setFixedSize(20, 34)

        grupo_wifi = QWidget()
        layout_wifi = QHBoxLayout(grupo_wifi)
        layout_wifi.setContentsMargins(0, 0, 0, 0)
        layout_wifi.setSpacing(3)
        self.indicador_senal_wifi = IndicadorSenalWiFi()
        layout_wifi.addWidget(self.indicador_senal_wifi)
        layout_wifi.addSpacing(4)
        layout_wifi.addWidget(self.radio_wifi)
        layout_wifi.addWidget(self.edit_ip)

        grupo_com = QWidget()
        layout_com = QHBoxLayout(grupo_com)
        layout_com.setContentsMargins(0, 0, 0, 0)
        layout_com.setSpacing(3)
        layout_com.addWidget(self.radio_usb)
        layout_com.addWidget(self.combo_com)

        # Cabecera: controles de comunicación agrupados en este orden:
        # WiFi/IP, COM, actualizar puertos y conectar. Quitar alarma queda aparte.
        comunicacion.addStretch(1)
        comunicacion.addWidget(grupo_wifi)
        comunicacion.addSpacing(24)
        comunicacion.addWidget(grupo_com)
        comunicacion.addSpacing(14)
        comunicacion.addWidget(self.boton_actualizar_puertos)
        comunicacion.addSpacing(12)
        comunicacion.addWidget(self.boton_conectar)
        comunicacion.addSpacing(10)
        # Estado USB/WiFi en cabecera, entre conectar y quitar alarma.
        comunicacion.addWidget(self.indicador_usb)
        comunicacion.addStretch(1)
        comunicacion.addWidget(self.boton_soft_reset)
        comunicacion.addSpacing(6)
        comunicacion.addWidget(self.boton_quitar_alarma)
        principal.addWidget(panel_comunicacion)
        self.timer_senal_wifi = QTimer(self)
        self.timer_senal_wifi.setInterval(5000)
        self.timer_senal_wifi.timeout.connect(self.actualizar_senal_wifi)
        # V3.68: no realizar consultas WiFi al arrancar; el timer se activa
        # únicamente tras confirmar la conexión con FluidNC.

        zona = QHBoxLayout()
        zona.setSpacing(12)
        izquierda = Panel("")
        izquierda.setMinimumWidth(400)
        centro = Panel("VISUALIZACIÓN CNC")
        centro.setMinimumWidth(500)
        derecha = Panel("AJUSTES DE FLUIDNC")
        derecha.setMinimumWidth(285)

        # Coordenadas: botones de cero a la izquierda, ajuste manual Z en el centro y lecturas a la derecha.
        coordenadas = QGroupBox("POSICIÓN DE LOS EJES")
        coord_layout = QGridLayout(coordenadas)
        coord_layout.setHorizontalSpacing(9)
        self.posiciones = {}
        for fila, eje in enumerate(("X", "Y", "Z")):
            nombre = QPushButton(eje)
            nombre.setObjectName("displayZeroButton")
            nombre.setFixedSize(34, 30)
            nombre.setToolTip(f"Poner a cero la coordenada de trabajo {eje}, sin mover el motor")
            nombre.clicked.connect(lambda checked=False, e=eje: self.poner_cero_display(e))
            self.boton_cero[eje] = nombre
            valor = QLabel("0.000")
            valor.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            valor.setStyleSheet(f"color: {TEXTO}; font-size: 17px; font-weight: bold;")
            self.posiciones[eje] = valor
            coord_layout.addWidget(nombre, fila, 0)
            coord_layout.addWidget(valor, fila, 2)

        # Spinbox persistente: no se sobrescribe con las lecturas realtime de WPos.
        self.spin_z_trabajo = QDoubleSpinBox()
        self.spin_z_trabajo.setDecimals(3)
        self.spin_z_trabajo.setRange(-9999.0, 9999.0)
        self.spin_z_trabajo.setSingleStep(1.0)
        self.spin_z_trabajo.setValue(0.0)
        self.spin_z_trabajo.setSuffix(" mm")
        self.spin_z_trabajo.setMinimumWidth(132)
        self.spin_z_trabajo.setMinimumHeight(38)
        self.spin_z_trabajo.setStyleSheet("QDoubleSpinBox{font-size:16px;font-weight:bold;padding:4px;}")
        self.spin_z_trabajo.setToolTip("Valor objetivo de coordenada de trabajo Z. Las flechas avanzan de 1 mm. No mueve físicamente la fresa.")
        self.btn_aplicar_z_trabajo = QPushButton("APLICAR Z")
        self.btn_aplicar_z_trabajo.setMinimumHeight(27)
        self.btn_aplicar_z_trabajo.setToolTip("Asigna el valor indicado a la coordenada de trabajo Z en FluidNC, sin mover el eje.")
        self.btn_aplicar_z_trabajo.clicked.connect(self.aplicar_coordenada_z_manual)
        z_col = QVBoxLayout()
        z_col.setContentsMargins(0, 0, 0, 0)
        z_col.setSpacing(3)
        z_col.addWidget(self.spin_z_trabajo)
        z_col.addWidget(self.btn_aplicar_z_trabajo)
        coord_layout.addLayout(z_col, 0, 1, 3, 1)

        boton_zero_all = QPushButton("ZERO\nALL")
        boton_zero_all.setObjectName("displayZeroAllButton")
        boton_zero_all.setToolTip("Poner a cero las coordenadas de trabajo X, Y y Z a la vez, sin mover los motores")
        boton_zero_all.setMinimumWidth(62)
        boton_zero_all.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        boton_zero_all.clicked.connect(self.poner_cero_todo)
        coord_layout.addWidget(boton_zero_all, 0, 3, 3, 1)
        # Panel POSICIÓN DE LOS EJES: se conserva internamente porque algunas
        # rutinas de diagnóstico y retorno a cero consultan sus lecturas, pero
        # se oculta de la pantalla principal. Era un panel temporal de pruebas
        # y comprimía innecesariamente los controles de movimiento manual.
        coordenadas.hide()
        izquierda.layout_panel.addWidget(coordenadas)

        # Panel de movimiento manual: tres tarjetas de ejes y dos barras horizontales.
        movimiento = QFrame()
        movimiento.setObjectName("manualPanel")
        movimiento_layout = QVBoxLayout(movimiento)
        movimiento_layout.setContentsMargins(4, 4, 4, 4)
        movimiento_layout.setSpacing(10)

        titulo_movimiento = QLabel("MOVIMIENTO MANUAL DE EJES")
        titulo_movimiento.setObjectName("manualTitle")
        movimiento_layout.addWidget(titulo_movimiento)

        tarjetas_ejes = QHBoxLayout()
        tarjetas_ejes.setSpacing(8)

        def crear_tarjeta_eje(eje, simbolo_menos, simbolo_mas):
            tarjeta = QFrame()
            tarjeta.setObjectName("axisCard")
            tarjeta_layout = QVBoxLayout(tarjeta)
            tarjeta_layout.setContentsMargins(7, 9, 7, 9)
            tarjeta_layout.setSpacing(7)

            titulo_eje = QLabel(f"EJE {eje}")
            titulo_eje.setObjectName("axisTitle")
            titulo_eje.setAlignment(Qt.AlignmentFlag.AlignCenter)
            tarjeta_layout.addWidget(titulo_eje)

            # Movimiento por pasos: un toque ejecuta la distancia seleccionada.
            fila_botones = QHBoxLayout()
            fila_botones.setSpacing(5)
            boton_menos = self.crear_boton_jog(f"{eje}-", simbolo_menos)
            boton_mas = self.crear_boton_jog(f"{eje}+", simbolo_mas)
            fila_botones.addStretch()
            fila_botones.addWidget(boton_menos)
            fila_botones.addWidget(boton_mas)
            fila_botones.addStretch()
            tarjeta_layout.addLayout(fila_botones)

            separador = QFrame()
            separador.setObjectName("axisDivider")
            separador.setFixedHeight(1)
            tarjeta_layout.addWidget(separador)

            etiqueta_continuo = QLabel("CONTINUO · 0–400 mm")
            etiqueta_continuo.setObjectName("continuousTitle")
            etiqueta_continuo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            tarjeta_layout.addWidget(etiqueta_continuo)

            # Movimiento continuo: se repiten tramos cortos mientras se mantiene
            # pulsada la flecha; al soltarla se envía cancelación inmediata.
            fila_continua = QHBoxLayout()
            fila_continua.setSpacing(5)
            boton_continuo_menos = self.crear_boton_jog_continuo(
                f"{eje}-", simbolo_menos
            )
            boton_continuo_mas = self.crear_boton_jog_continuo(
                f"{eje}+", simbolo_mas
            )
            fila_continua.addStretch()
            fila_continua.addWidget(boton_continuo_menos)
            fila_continua.addWidget(boton_continuo_mas)
            fila_continua.addStretch()
            tarjeta_layout.addLayout(fila_continua)

            return (
                tarjeta, boton_menos, boton_mas,
                boton_continuo_menos, boton_continuo_mas
            )

        (
            tarjeta_x, self.boton_x_menos, self.boton_x_mas,
            self.boton_x_continuo_menos, self.boton_x_continuo_mas
        ) = crear_tarjeta_eje("X", "◀", "▶")
        (
            tarjeta_y, self.boton_y_menos, self.boton_y_mas,
            self.boton_y_continuo_menos, self.boton_y_continuo_mas
        ) = crear_tarjeta_eje("Y", "▼", "▲")
        (
            tarjeta_z, self.boton_z_menos, self.boton_z_mas,
            self.boton_z_continuo_menos, self.boton_z_continuo_mas
        ) = crear_tarjeta_eje("Z", "▼", "▲")

        tarjetas_ejes.addWidget(tarjeta_x, 1)
        tarjetas_ejes.addWidget(tarjeta_y, 1)
        tarjetas_ejes.addWidget(tarjeta_z, 1)
        movimiento_layout.addLayout(tarjetas_ejes)

        controles_barras = QHBoxLayout()
        controles_barras.setSpacing(8)

        # Velocidad de desplazamiento manual: valor inicial solicitado 700 mm/min.
        # El recorrido continuo de 0–400 mm y los demás controles se conservan.
        tarjeta_velocidad = QFrame()
        tarjeta_velocidad.setObjectName("sliderCard")
        velocidad_layout = QVBoxLayout(tarjeta_velocidad)
        velocidad_layout.setContentsMargins(9, 8, 9, 8)
        velocidad_layout.setSpacing(6)

        fila_titulo_velocidad = QHBoxLayout()
        titulo_velocidad = QLabel("VELOCIDAD DE DESPLAZAMIENTO")
        titulo_velocidad.setObjectName("sliderTitle")
        self.etiqueta_velocidad = QLabel("700 mm/min")
        self.etiqueta_velocidad.setObjectName("sliderValue")
        fila_titulo_velocidad.addWidget(titulo_velocidad)
        fila_titulo_velocidad.addStretch()
        fila_titulo_velocidad.addWidget(self.etiqueta_velocidad)
        velocidad_layout.addLayout(fila_titulo_velocidad)

        self.velocidad = QSlider(Qt.Orientation.Horizontal)
        self.velocidad.setObjectName("velocitySlider")
        self.velocidad.setRange(50, 2000)
        self.velocidad.setSingleStep(10)
        self.velocidad.setPageStep(100)
        self.velocidad.setValue(700)
        self.velocidad.setTracking(True)
        self.velocidad.setToolTip("Velocidad de movimiento manual: 50 a 2000 mm/min")
        self.velocidad.valueChanged.connect(self.actualizar_etiqueta_velocidad)
        velocidad_layout.addWidget(self.velocidad)

        extremos_velocidad = QHBoxLayout()
        minimo_velocidad = QLabel("50")
        maximo_velocidad = QLabel("2000 mm/min")
        for etiqueta in (minimo_velocidad, maximo_velocidad):
            etiqueta.setObjectName("sliderRange")
        extremos_velocidad.addWidget(minimo_velocidad)
        extremos_velocidad.addStretch()
        extremos_velocidad.addWidget(maximo_velocidad)
        velocidad_layout.addLayout(extremos_velocidad)
        controles_barras.addWidget(tarjeta_velocidad, 1)

        # Distancia por pulsación: 0,1 a 100 mm, inicialmente 1 mm.
        tarjeta_distancia = QFrame()
        tarjeta_distancia.setObjectName("sliderCard")
        distancia_layout = QVBoxLayout(tarjeta_distancia)
        distancia_layout.setContentsMargins(9, 8, 9, 8)
        distancia_layout.setSpacing(6)

        fila_titulo_distancia = QHBoxLayout()
        titulo_distancia = QLabel("DISTANCIA POR PULSACIÓN")
        titulo_distancia.setObjectName("sliderTitle")
        self.etiqueta_distancia = QLabel("1,0 mm")
        self.etiqueta_distancia.setObjectName("sliderValue")
        fila_titulo_distancia.addWidget(titulo_distancia)
        fila_titulo_distancia.addStretch()
        fila_titulo_distancia.addWidget(self.etiqueta_distancia)
        distancia_layout.addLayout(fila_titulo_distancia)

        self.distancia = QSlider(Qt.Orientation.Horizontal)
        self.distancia.setObjectName("distanceSlider")
        self.distancia.setRange(1, 1000)       # 0,1 a 100,0 mm
        self.distancia.setSingleStep(1)        # ajuste fino de 0,1 mm
        self.distancia.setPageStep(10)         # salto de 1,0 mm
        self.distancia.setValue(10)            # valor inicial: 1,0 mm
        self.distancia.setTracking(True)
        self.distancia.setToolTip("Distancia por pulsación: de 0,1 a 100 mm")
        self.distancia.valueChanged.connect(self.actualizar_etiqueta_distancia)
        distancia_layout.addWidget(self.distancia)

        extremos_distancia = QHBoxLayout()
        minimo_distancia = QLabel("0,1 mm")
        maximo_distancia = QLabel("100 mm")
        for etiqueta in (minimo_distancia, maximo_distancia):
            etiqueta.setObjectName("sliderRange")
        extremos_distancia.addWidget(minimo_distancia)
        extremos_distancia.addStretch()
        extremos_distancia.addWidget(maximo_distancia)
        distancia_layout.addLayout(extremos_distancia)
        controles_barras.addWidget(tarjeta_distancia, 1)

        movimiento_layout.addLayout(controles_barras)

        # Se conservan todos los controles originales y sus conexiones para
        # poder recuperarlos más adelante, pero se retiran de la vista principal.
        movimiento.hide()
        izquierda.layout_panel.addWidget(movimiento)

        # Mando gráfico solicitado: por ahora es una presentación visual; no
        # envía órdenes a los motores. Los controles manuales originales siguen
        # existiendo ocultos y la gestión de teclado permanece intacta.
        ruta_mando = pathlib.Path(__file__).resolve().parent / "assets" / "mando_manual_neon.png"
        self.mando_manual_visual = ImagenEscalada(ruta_mando)
        self.mando_manual_visual.iniciar_callback = lambda direccion: self.iniciar_jog_continuo(direccion, None)
        self.mando_manual_visual.detener_callback = self.detener_todo_usuario
        self.mando_manual_visual.ajustar_velocidad_callback = self.ajustar_velocidad_manual
        self.velocidad.valueChanged.connect(self.mando_manual_visual.actualizar_velocidad_visual)
        self.mando_manual_visual.actualizar_velocidad_visual(self.velocidad.value())
        izquierda.layout_panel.addWidget(self.mando_manual_visual, 0)  # V3.50: mando más compacto para elevar los paneles inferiores
        # V3.50: el mando gráfico se compacta verticalmente; los paneles inferiores
        # quedan agrupados más cerca, dejando espacio libre en la parte inferior.

        # NUEVO V2.01: mejora visual de los paneles ARCHIVOS y EJECUCIÓN.
        # Solo cambia tamaño, contraste y colores; la roseta y la lógica existente no se modifican.
        estilo_panel_nuevo = (
            "QFrame#panelArchivos, QFrame#panelEjecucionNueva, QFrame#panelMuestreoNuevo {"
            "background:#101e30; border:2px solid #168fbd; border-radius:10px;}"
        )
        estilo_titulo_nuevo = (
            "QLabel { color:#f1f6ff; font-size:15px; font-weight:900; "
            "padding:3px 5px; border:0px; }"
        )
        estilo_boton_archivo_base = (
            "QPushButton { color:white; border:1px solid; border-radius:7px; "
            "font-size:14px; font-weight:800; padding:8px 7px; }"
            "QPushButton:hover { border:2px solid #ffffff; }"
            "QPushButton:pressed { padding-top:10px; }"
        )
        estilo_boton_ejecucion_base = (
            "QPushButton { border:2px solid; border-radius:8px; "
            "font-size:14px; font-weight:900; padding:9px 5px; }"
            "QPushButton:hover { border:2px solid white; }"
            "QPushButton:pressed { padding-top:11px; }"
        )

        self.panel_archivos_nuevo = QFrame()
        self.panel_archivos_nuevo.setObjectName("panelArchivos")
        self.panel_archivos_nuevo.setStyleSheet(estilo_panel_nuevo)
        archivos_nuevo_layout = QVBoxLayout(self.panel_archivos_nuevo)
        archivos_nuevo_layout.setContentsMargins(10, 8, 10, 10)
        archivos_nuevo_layout.setSpacing(7)
        titulo_archivos_nuevo = QLabel("ARCHIVOS")
        titulo_archivos_nuevo.setStyleSheet(estilo_titulo_nuevo)
        archivos_nuevo_layout.addWidget(titulo_archivos_nuevo)
        fila_archivos_nueva = QHBoxLayout()
        fila_archivos_nueva.setSpacing(7)
        self.boton_load_file_nuevo = QPushButton("Load File")
        self.boton_load_file_nuevo.setMinimumHeight(50)
        self.boton_load_file_nuevo.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon))
        self.boton_load_file_nuevo.setIconSize(QSize(30, 30))
        self.boton_load_file_nuevo.setStyleSheet(self.boton_load_file_nuevo.styleSheet() + "QPushButton { font-size:15px; }")
        self.boton_load_file_nuevo.setStyleSheet(
            estilo_boton_archivo_base +
            "QPushButton { background:#1269b5; border-color:#48b5ff; }"
            "QPushButton:hover { background:#197fd5; }"
        )
        self.boton_desplegable_archivos_nuevo = QPushButton("▼")
        self.boton_desplegable_archivos_nuevo.setFixedSize(48, 50)
        self.boton_desplegable_archivos_nuevo.setStyleSheet(
            estilo_boton_archivo_base +
            "QPushButton { background:#245c91; border-color:#56a8e8; font-size:17px; }"
            "QPushButton:hover { background:#3279b7; }"
        )
        self.boton_actualizar_archivos_nuevo = QPushButton("⟳")
        self.boton_actualizar_archivos_nuevo.setFixedSize(48, 50)
        self.boton_actualizar_archivos_nuevo.setStyleSheet(
            estilo_boton_archivo_base +
            "QPushButton { background:#087f83; border-color:#39d4cf; font-size:22px; }"
            "QPushButton:hover { background:#0a9c9e; }"
        )
        self.boton_cerrar_archivos_nuevo = QPushButton("✕")
        self.boton_cerrar_archivos_nuevo.setFixedSize(48, 50)
        self.boton_cerrar_archivos_nuevo.setStyleSheet(
            estilo_boton_archivo_base +
            "QPushButton { background:#9c303d; border-color:#ff7883; font-size:20px; }"
            "QPushButton:hover { background:#c13b4b; }"
        )
        for boton in (self.boton_load_file_nuevo, self.boton_desplegable_archivos_nuevo,
                      self.boton_actualizar_archivos_nuevo, self.boton_cerrar_archivos_nuevo):
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
        self.boton_load_file_nuevo.setToolTip("Abrir y cargar un archivo G-code del ordenador")
        self.boton_desplegable_archivos_nuevo.setToolTip("Mostrar los últimos archivos G-code utilizados")
        self.boton_actualizar_archivos_nuevo.setToolTip("Volver a cargar el G-code actual desde el disco")
        self.boton_cerrar_archivos_nuevo.setToolTip("Cerrar el G-code cargado y limpiar su vista previa")
        self.boton_load_file_nuevo.clicked.connect(self.abrir_archivos_pc)
        self.boton_desplegable_archivos_nuevo.clicked.connect(self.mostrar_archivos_recientes)
        self.boton_actualizar_archivos_nuevo.clicked.connect(self.recargar_gcode_actual)
        self.boton_cerrar_archivos_nuevo.clicked.connect(self.cerrar_gcode_actual)
        fila_archivos_nueva.addWidget(self.boton_load_file_nuevo, 1)
        fila_archivos_nueva.addWidget(self.boton_desplegable_archivos_nuevo)
        fila_archivos_nueva.addWidget(self.boton_actualizar_archivos_nuevo)
        fila_archivos_nueva.addWidget(self.boton_cerrar_archivos_nuevo)
        archivos_nuevo_layout.addLayout(fila_archivos_nueva)
        izquierda.layout_panel.addWidget(self.panel_archivos_nuevo)
        # V3.23: un poco más de aire entre el mando gráfico y ARCHIVOS.
        izquierda.layout_panel.insertSpacing(izquierda.layout_panel.indexOf(self.panel_archivos_nuevo), 8)

        self.panel_ejecucion_nuevo = QFrame()
        self.panel_ejecucion_nuevo.setObjectName("panelEjecucionNueva")
        self.panel_ejecucion_nuevo.setStyleSheet(estilo_panel_nuevo)
        ejecucion_nueva_layout = QVBoxLayout(self.panel_ejecucion_nuevo)
        ejecucion_nueva_layout.setContentsMargins(10, 8, 10, 10)
        ejecucion_nueva_layout.setSpacing(7)
        titulo_ejecucion_nuevo = QLabel("EJECUCIÓN")
        titulo_ejecucion_nuevo.setStyleSheet(estilo_titulo_nuevo)
        ejecucion_nueva_layout.addWidget(titulo_ejecucion_nuevo)
        fila_ejecucion_nueva = QHBoxLayout()
        fila_ejecucion_nueva.setSpacing(7)
        self.boton_start_nuevo = QPushButton("▶  Start")
        self.boton_start_nuevo.setStyleSheet("QPushButton { font-size:18px; }")
        self.boton_pause_nuevo = QPushButton("Ⅱ  Pause")
        self.boton_stop_nuevo = QPushButton("⬡  Stop")
        self.boton_blk_nuevo = QPushButton("BLK")
        self.boton_edit_nuevo = QPushButton("EDIT")
        self.boton_start_nuevo.setStyleSheet(
            estilo_boton_ejecucion_base +
            "QPushButton { background:#087d48; color:#ffffff; border-color:#39e58b; font-size:18px; }"
            "QPushButton:hover { background:#0b9c5b; border:2px solid white; }"
        )
        self.boton_pause_nuevo.setStyleSheet(
            estilo_boton_ejecucion_base +
            "QPushButton { background:#9a6a08; color:#ffffff; border-color:#ffd15a; }"
            "QPushButton:hover { background:#b9820b; border:2px solid white; }"
        )
        self.boton_stop_nuevo.setStyleSheet(
            estilo_boton_ejecucion_base +
            "QPushButton { background:#a32635; color:#ffffff; border-color:#ff6675; }"
            "QPushButton:hover { background:#c83243; border:2px solid white; }"
        )
        self.boton_blk_nuevo.setStyleSheet(
            estilo_boton_ejecucion_base +
            "QPushButton { background:#0754a8; color:#ffffff; border-color:#12bfff; }"
            "QPushButton:hover { background:#0868c9; border:2px solid white; }"
        )
        self.boton_edit_nuevo.setStyleSheet(
            estilo_boton_ejecucion_base +
            "QPushButton { background:#c02d82; color:#ffffff; border-color:#ff8bd1; }"
            "QPushButton:hover { background:#d83c98; border:2px solid white; }"
        )
        for boton in (self.boton_start_nuevo, self.boton_pause_nuevo, self.boton_stop_nuevo, self.boton_blk_nuevo, self.boton_edit_nuevo):
            boton.setMinimumHeight(48)
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            fila_ejecucion_nueva.addWidget(boton, 1)
        self.boton_edit_nuevo.setToolTip("EDIT · función pendiente")
        self.boton_edit_nuevo.clicked.connect(self.abrir_editor_gcode)
        self.boton_blk_nuevo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.boton_blk_nuevo.setToolTip("Abrir la pantalla de ejecución por bloques / paso a paso")
        self.boton_blk_nuevo.clicked.connect(self.abrir_blk_desde_principal)
        ejecucion_nueva_layout.addLayout(fila_ejecucion_nueva)
        izquierda.layout_panel.addWidget(self.panel_ejecucion_nuevo)

        # V2.08: panel independiente de MUESTREO PCB, con el mismo diseño
        # que EJECUCIÓN. Se reutiliza el botón original y su conexión existente.
        # La separación la aporta el layout padre: exactamente 10 px.
        self.panel_muestreo_nuevo = QFrame()
        self.panel_muestreo_nuevo.setObjectName("panelMuestreoNuevo")
        self.panel_muestreo_nuevo.setStyleSheet(estilo_panel_nuevo)
        muestreo_nuevo_layout = QVBoxLayout(self.panel_muestreo_nuevo)
        muestreo_nuevo_layout.setContentsMargins(10, 8, 10, 10)
        muestreo_nuevo_layout.setSpacing(7)
        titulo_muestreo_nuevo = QLabel("MUESTREO PCB")
        titulo_muestreo_nuevo.setStyleSheet(estilo_titulo_nuevo)
        muestreo_nuevo_layout.addWidget(titulo_muestreo_nuevo)
        # Altura igual al botón Load File (50 px); separación texto/icono conservada.
        self.boton_palpado.setFixedHeight(50)
        self.boton_palpado.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.boton_palpado.setToolTip(
            "Iniciar el muestreo de la superficie de la PCB con la sonda"
        )
        muestreo_nuevo_layout.addWidget(self.boton_palpado)
        izquierda.layout_panel.addWidget(self.panel_muestreo_nuevo)

        # V3.87: contorno blanco por posición del cursor, también en botones desactivados.
        # Se comprueba la posición global del cursor, sin cambiar el estado ni las acciones.
        self._botones_hover_v387 = (
            self.boton_start_nuevo, self.boton_pause_nuevo, self.boton_stop_nuevo,
            self.boton_blk_nuevo, self.boton_edit_nuevo, self.boton_palpado,
            self.boton_conectar
        )
        for _b_hover in self._botones_hover_v387:
            _b_hover.setProperty("hoverV387", False)
            _b_hover.setStyleSheet(_b_hover.styleSheet() +
                ' QPushButton[hoverV387="true"] { border:2px solid white; }')
        def _actualizar_hover_v387():
            _pos_cursor = QCursor.pos()
            for _b_hover in self._botones_hover_v387:
                _dentro = _b_hover.rect().contains(_b_hover.mapFromGlobal(_pos_cursor))
                if _b_hover.property("hoverV387") != _dentro:
                    _b_hover.setProperty("hoverV387", _dentro)
                    _b_hover.style().unpolish(_b_hover)
                    _b_hover.style().polish(_b_hover)
                    _b_hover.update()
        self._timer_hover_v387 = QTimer(self)
        self._timer_hover_v387.setInterval(60)
        self._timer_hover_v387.timeout.connect(_actualizar_hover_v387)
        self._timer_hover_v387.start()

        # START sustituye al antiguo botón CREAR PCB y conserva exactamente su acción.
        self.boton_start_nuevo.clicked.connect(self.iniciar_programa)
        self.boton_start_nuevo.setEnabled(False)

        # V2.09: se elimina el panel de selección de carpeta; Load File conserva
        # internamente la última carpeta utilizada para abrir el selector.

        # Lectura simultánea de coordenadas de trabajo y máquina en pantalla principal.
        # MPos es la coordenada física de máquina comunicada por FluidNC;
        # WPos es la coordenada del sistema de trabajo. Ambas son de solo lectura.
        wpos_box = QGroupBox("POSICIÓN REAL DE LOS EJES · WPos / MPos")
        wpos_layout = QGridLayout(wpos_box)
        wpos_layout.setContentsMargins(10, 7, 10, 7)
        wpos_layout.setHorizontalSpacing(12)
        wpos_layout.setVerticalSpacing(3)
        self.wpos_main_labels = {}
        for col, axis in enumerate(("X", "Y", "Z")):
            axis_label = QLabel(axis)
            axis_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            axis_label.setStyleSheet("color:#f0c000;font-size:12px;font-weight:800;")
            value_label = QLabel("—")
            value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            value_label.setMinimumWidth(82)
            value_label.setStyleSheet(
                "font-family:Consolas,monospace;font-size:16px;"
                "font-weight:bold;color:#e8edf2;background:#171b21;"
                "border:1px solid #566171;border-radius:5px;padding:5px;"
            )
            wpos_layout.addWidget(axis_label, 0, col)
            wpos_layout.addWidget(value_label, 1, col)
            self.wpos_main_labels[axis] = value_label
        # Se elimina la línea de estado intermedia para compactar el panel.
        # Se conserva el atributo como etiqueta oculta porque la actualización
        # de estado de la aplicación todavía lo utiliza internamente.
        self.wpos_main_status = QLabel("")
        self.wpos_main_status.hide()
        self.mpos_main_labels = {}
        for col, axis in enumerate(("X", "Y", "Z")):
            axis_label = QLabel(axis)
            axis_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            axis_label.setStyleSheet("color:#70e0a0;font-size:12px;font-weight:800;")
            value_label = QLabel("—")
            value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            value_label.setMinimumWidth(82)
            value_label.setStyleSheet(
                "font-family:Consolas,monospace;font-size:16px;"
                "font-weight:bold;color:#e8edf2;background:#171b21;"
                "border:1px solid #39865b;border-radius:5px;padding:5px;"
            )
            wpos_layout.addWidget(axis_label, 2, col)
            wpos_layout.addWidget(value_label, 3, col)
            self.mpos_main_labels[axis] = value_label
        # V3.99: botones ZERO ALL y GOTO CERO en la misma fila, misma altura.
        self.boton_cero_xyz_principal = QPushButton("PONER X · Y · Z A CERO")
        self.boton_cero_xyz_principal.setFixedHeight(50)
        self.boton_cero_xyz_principal.setStyleSheet(
            "QPushButton { background:#b52232; color:#ffffff; "
            "border:2px solid #ff6675; border-radius:8px; "
            "font-size:11px; font-weight:800; padding:5px 4px; }"
            "QPushButton:hover { background:#d43143; border:2px solid #ffffff; }"
            "QPushButton:pressed { background:#8e1927; }"
        )
        self.boton_cero_xyz_principal.setToolTip(
            "Asigna simultáneamente X=0, Y=0 y Z=0 en las coordenadas de trabajo. "
            "No mueve físicamente los ejes."
        )
        self.boton_cero_xyz_principal.clicked.connect(self.poner_cero_todo)
        self.boton_goto_cero = QPushButton("GOTO CERO")
        self.boton_goto_cero.setFixedHeight(50)
        self.boton_goto_cero.setStyleSheet(
            "QPushButton { background:#168443; color:#ffffff; "
            "border:2px solid #54c783; border-radius:8px; "
            "font-size:12px; font-weight:800; padding:5px 4px; }"
            "QPushButton:hover { background:#209b53; border:2px solid #ffffff; }"
            "QPushButton:pressed { background:#106333; }"
        )
        self.boton_goto_cero.setToolTip(
            "Retorno seguro: subir Z hasta 5 mm (si está por debajo), "
            "volver X e Y a cero y mantener Z elevada."
        )
        self.boton_goto_cero.clicked.connect(self.goto_cero_seguro)
        wpos_layout.setRowMinimumHeight(5, 8)
        wpos_layout.addWidget(self.boton_cero_xyz_principal, 6, 0, 1, 2)
        wpos_layout.addWidget(self.boton_goto_cero, 6, 2, 1, 1)

        self.resultado_retirada_z = QLabel("Resultado de retirada Z: pendiente de muestreo")
        self.resultado_retirada_z.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.resultado_retirada_z.setMinimumHeight(30)
        self.resultado_retirada_z.setStyleSheet(
            "QLabel { background:#171b21; color:#f0c000; border:1px solid #566171; "
            "border-radius:5px; padding:5px; font-size:13px; font-weight:800; }"
        )
        wpos_layout.addWidget(self.resultado_retirada_z, 7, 0, 1, 3)
        self.resultado_retirada_z.hide()  # Ocultar diagnostico visual, sin eliminar su actualizacion

        # V2.61: segunda lectura independiente, en amarillo muy visible.
        # Se alimenta directamente de probe_state_data["mpos_z_delta"],
        # sin reutilizar el texto ni el formato de RESULTADO RETIRADA Z.
        self.prueba_variable_retirada_z = QLabel("PRUEBA VARIABLE mpos_z_delta: esperando muestreo")
        self.prueba_variable_retirada_z.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.prueba_variable_retirada_z.setMinimumHeight(36)
        self.prueba_variable_retirada_z.setWordWrap(True)
        self.prueba_variable_retirada_z.setStyleSheet(
            "QLabel { background:#282300; color:#ffeb00; border:2px solid #ffeb00; "
            "border-radius:5px; padding:6px; font-family:Consolas,monospace; "
            "font-size:14px; font-weight:900; }"
        )
        wpos_layout.addWidget(self.prueba_variable_retirada_z, 8, 0, 1, 3)
        self.prueba_variable_retirada_z.hide()  # Ocultar diagnostico visual, conservar logica
        # V2.50: se retira el botón temporal APLICAR RESULTADO A Z.
        izquierda.layout_panel.addWidget(wpos_box)

        # Se elimina de la pantalla principal el panel REFERENCIAS DE COORDENADAS.
        izquierda.layout_panel.addStretch()

        self.workspace_panel = centro
        self.workspace_placeholder = QLabel("ÁREA DE TRABAJO\n\nCarga un archivo G-code para visualizar su trayectoria")
        self.workspace_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.workspace_placeholder.setStyleSheet(
            f"color: #8b96a5; font-size: 18px; border: 1px dashed {BORDE};"
        )
        centro.layout_panel.addWidget(self.workspace_placeholder, 1)
        # V3.49 (prueba visual): EJECUCIÓN se coloca debajo del área de trabajo.
        # Se reduce su altura para dejar más espacio a la vista previa; no se altera la lógica.
        izquierda.layout_panel.removeWidget(self.panel_ejecucion_nuevo)
        centro.layout_panel.addWidget(self.panel_ejecucion_nuevo, 0)
        self.panel_ejecucion_nuevo.setMaximumHeight(128)
        for boton in (self.boton_start_nuevo, self.boton_pause_nuevo, self.boton_stop_nuevo, self.boton_blk_nuevo, self.boton_edit_nuevo):
            boton.setFixedHeight(48)  # V3.85: altura uniforme en los cinco botones
        self.workspace_gcode_editor = None
        self.workspace_gcode_highlighter = None
        self.workspace_gcode_plot = None
        self.tracking_widget = None
        self.tracking_dialog = None
        self.tracking_filename = None
        self.tracking_content = ""
        if self.workspace_gcode_editor is not None:
            panel.layout_panel.removeWidget(self.workspace_gcode_editor)
            self.workspace_gcode_editor.deleteLater()
            self.workspace_gcode_editor = None
            self.workspace_gcode_highlighter = None
        if self.workspace_placeholder is not None:
            self.workspace_placeholder.setText("ÁREA DE TRABAJO\n\nCarga un archivo G-code para visualizar su trayectoria")
            self.workspace_placeholder.show()
        self.pc_gcode_path = None
        self.pc_gcode_lines = []
        self.pc_gcode_cut_depth = None

        # Parámetros: se rellenan leyendo $$ de FluidNC
        ajustes = QGroupBox("PARÁMETROS DE MOVIMIENTO")
        ajustes_grid = QGridLayout(ajustes)
        ajustes_grid.setHorizontalSpacing(10)
        ajustes_grid.setVerticalSpacing(13)
        ajustes_grid.setContentsMargins(10, 8, 10, 18)
        self.campos = {}

        def campo(nombre, fila, valor, sufijo=""):
            etiqueta = QLabel(nombre)
            etiqueta.setStyleSheet("font-size: 13px;")
            entrada = QDoubleSpinBox()
            es_velocidad = nombre.startswith("Velocidad")
            # La pantalla muestra mm/s; FluidNC recibe mm/min.
            entrada.setRange(0.001, 1000.0 if es_velocidad else 1000000.0)
            entrada.setDecimals(0)  # Mostrar los parámetros como números enteros; valor interno sin alterar
            entrada.setSingleStep(0.1 if es_velocidad else 1.0)
            entrada.setValue(valor)
            entrada.setSuffix(sufijo)
            entrada.setMinimumWidth(125)
            entrada.setMinimumHeight(34)
            entrada.setStyleSheet("QDoubleSpinBox { font-size: 13px; padding: 3px 5px; }")
            entrada.setEnabled(False)
            ajustes_grid.addWidget(etiqueta, fila, 0)
            ajustes_grid.addWidget(entrada, fila, 1)
            self.campos[nombre] = entrada

        campo("Velocidad X", 0, 1000 / 60, " mm/s")
        campo("Velocidad Y", 1, 1000 / 60, " mm/s")
        campo("Velocidad Z", 2, 1000 / 60, " mm/s")
        campo("Pasos X", 3, 320, " steps/mm")
        campo("Pasos Y", 4, 320, " steps/mm")
        campo("Pasos Z", 5, 320, " steps/mm")
        derecha.layout_panel.addWidget(ajustes)

        # V3.46: ajuste de centrado vertical del panel de parámetros.
        # V3.45: retirado visualmente el bloque CONTROL DEL LÁSER.
        # El panel de parámetros se espacía y amplía para mejorar legibilidad.

        # Indicadores en vivo de PROBE y finales de carrera dentro del panel derecho.
        # Se actualizan con cada respuesta '?' normal de FluidNC.
        grupo_pines = QGroupBox("SONDAS Y FINALES DE CARRERA")
        layout_pines = QVBoxLayout(grupo_pines)
        layout_pines.setContentsMargins(8, 10, 8, 8)
        layout_pines.setSpacing(6)
        self.indicadores_pines = {}
        for pin, nombre in (("P", "SONDA"), ("X", "X"), ("Y", "Y"), ("Z", "Z")):
            caja = QFrame()
            caja.setObjectName("indicadorPin")
            caja.setStyleSheet(
                "QFrame#indicadorPin { background-color: #252b33; "
                "border: 1px solid #566171; border-radius: 7px; }"
            )
            contenido = QHBoxLayout(caja)
            contenido.setContentsMargins(9, 4, 9, 4)
            contenido.setSpacing(8)
            punto = QLabel("●")
            punto.setStyleSheet("color: #8994a3; font-size: 17px;")
            texto_pin = QLabel(f"{nombre} - SIN DATOS")
            texto_pin.setStyleSheet(
                "color: #aab3bf; font-weight: bold; font-size: 11px;"
            )
            contenido.addWidget(punto)
            contenido.addWidget(texto_pin)
            contenido.addStretch()
            layout_pines.addWidget(caja)
            self.indicadores_pines[pin] = (punto, texto_pin, caja, nombre)
        derecha.layout_panel.addWidget(grupo_pines)
        self.resetear_indicadores_pines()

        # V2.53: retirado el botón manual G92 Z2 del panel derecho.

        # Consola manual FluidNC, situada justo debajo de los sensores.
        consola = QGroupBox("CONSOLA FLUIDNC")
        consola_layout = QVBoxLayout(consola)
        consola_layout.setContentsMargins(8, 8, 8, 8)
        consola_layout.setSpacing(5)
        self.consola_respuestas = QPlainTextEdit()
        self.consola_respuestas.setReadOnly(True)
        self.consola_respuestas.setPlaceholderText("Respuestas de FluidNC aparecerán aquí...")
        self.consola_respuestas.setMaximumBlockCount(0)
        self.consola_respuestas.setFixedHeight(105)
        self.consola_respuestas.setStyleSheet(
            "QPlainTextEdit { background:#171b21; color:#cbd5e1; border:1px solid #414955; "
            "border-radius:5px; font-family:Consolas; font-size:10px; }"
        )
        consola_layout.addWidget(self.consola_respuestas)
        fila_comando = QHBoxLayout()
        self.entrada_comando = QLineEdit()
        self.entrada_comando.setPlaceholderText("Comando FluidNC: $X, ?, $$, ...")
        self.entrada_comando.returnPressed.connect(self.enviar_comando_consola)
        self.boton_enviar_comando = QPushButton("ENVIAR")
        self.boton_enviar_comando.setFixedWidth(78)
        self.boton_enviar_comando.clicked.connect(self.enviar_comando_consola)
        fila_comando.addWidget(self.entrada_comando, 1)
        fila_comando.addWidget(self.boton_enviar_comando)
        consola_layout.addLayout(fila_comando)
        self.boton_consola_ampliada = QPushButton("ABRIR CONSOLA AMPLIADA")
        self.boton_consola_ampliada.setMinimumHeight(30)
        self.boton_consola_ampliada.setStyleSheet(
            "QPushButton { background:#b66a16; color:white; border:1px solid #e5a34c; "
            "border-radius:7px; font-weight:bold; padding:5px; }"
            "QPushButton:enabled:hover { background:#d17d20; border:2px solid #ffffff; }"
        )
        self.boton_consola_ampliada.clicked.connect(self.abrir_consola_ampliada)
        consola_layout.addWidget(self.boton_consola_ampliada)
        derecha.layout_panel.addWidget(consola)

        derecha.layout_panel.addStretch()

        botones_ajustes = QHBoxLayout()
        self.boton_leer = QPushButton("LEER")
        self.boton_leer.clicked.connect(self.leer_ajustes)
        self.boton_guardar = QPushButton("GUARDAR")
        self.boton_guardar.setEnabled(False)
        self.boton_guardar.clicked.connect(self.guardar_ajustes)
        botones_ajustes.addWidget(self.boton_leer)
        botones_ajustes.addWidget(self.boton_guardar)
        derecha.layout_panel.addLayout(botones_ajustes)

        self.aviso = QLabel("Pendiente de conexión USB")
        self.aviso.setAlignment(Qt.AlignmentFlag.AlignCenter)
        derecha.layout_panel.addWidget(self.aviso)

        zona.addWidget(izquierda, 3)
        zona.addWidget(centro, 5)
        zona.addWidget(derecha, 2)
        principal.addLayout(zona, 1)

        # V2.92: se elimina la franja inferior con el punto rojo y el texto
        # FLUIDNC. Los objetos internos se conservan porque la lógica de estado
        # los actualiza, pero ya no se muestran en pantalla.
        self.inferior = QLabel()
        self.inferior.hide()

        self.setStyleSheet(f"""
            QPushButton#sdMainButton {{
                background-color: #126477; color: #ffffff; border: 1px solid #258da0;
                border-radius: 9px; padding: 10px 16px; font-weight: bold;
            }}
            QPushButton#sdMainButton:hover {{ background-color: #18788c; }}
            QMainWindow, QWidget {{
                background-color: {FONDO};
                color: {TEXTO};
                font-family: Segoe UI;
                font-size: 12px;
            }}
            QFrame#panel {{
                background-color: {PANEL};
                border: 1px solid {BORDE};
                border-radius: 7px;
            }}
            QGroupBox {{
                border: 1px solid {BORDE};
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
                color: {AMARILLO};
            }}
            QPushButton#displayZeroButton {{
                background-color: #20242b;
                color: {AMARILLO};
                border: 1px solid #414955;
                border-radius: 3px;
                font-size: 16px;
                font-weight: bold;
                padding: 0px;
            }}
            QPushButton#displayZeroButton:enabled:hover {{
                background-color: #3a414b;
                border: 1px solid {AMARILLO};
            }}
            QPushButton#displayZeroButton:enabled:pressed {{
                background-color: #4a5059;
            }}
            QPushButton#displayZeroAllButton {{
                background:#087b86; color:white; font-size:12px; font-weight:bold;
                border:1px solid #20c5c9; border-radius:5px; padding:5px;
            }}
            QPushButton#displayZeroAllButton:hover {{ background:#109aa0; }}
            QPushButton#displayZeroAllButton:pressed {{ background:#075e68; }}
            QPushButton#displayZeroAllButton:disabled {{ background:#354657; color:#aeb9c4; }}
            QPushButton#displayZeroButton:disabled {{
                color: #777d86;
                background-color: #252a31;
            }}
            QPushButton {{
                background-color: #39424e;
                color: {TEXTO};
                border: 1px solid #566171;
                border-radius: 4px;
                padding: 5px;
            }}
            QPushButton:disabled {{
                background-color: #303640;
                color: #77818e;
            }}
            QDoubleSpinBox, QComboBox {{
                background-color: #20242b;
                border: 1px solid {BORDE};
                padding: 5px;
            }}
            QSlider::groove:horizontal {{
                height: 6px;
                background: #46505d;
                border-radius: 3px;
            }}
            QSlider::sub-page:horizontal {{
                background: {AMARILLO};
                border-radius: 3px;
            }}
            QSlider::add-page:horizontal {{
                background: #46505d;
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background: {AMARILLO};
                border: 1px solid #d4a900;
                width: 16px;
                height: 16px;
                margin: -6px 0;
                border-radius: 8px;
            }}
            QFrame#manualPanel {{
                background-color: #111e2b;
                border: 1px solid #2d4055;
                border-radius: 12px;
            }}
            QLabel#manualTitle {{
                color: #9eb9d8;
                font-size: 13px;
                font-weight: bold;
                letter-spacing: 1px;
                padding: 2px 4px;
            }}
            QFrame#axisCard {{
                background-color: #0d1925;
                border: 1px solid #2b4055;
                border-radius: 11px;
            }}
            QLabel#axisTitle {{
                color: #93aecb;
                font-size: 11px;
                font-weight: bold;
                letter-spacing: 1px;
            }}
            QPushButton#jogButton {{
                background-color: #132538;
                color: #b9c7d6;
                border: 1px solid #263c51;
                border-radius: 9px;
                min-width: 40px;
                min-height: 40px;
                padding: 0px;
                font-size: 23px;
                font-weight: bold;
            }}
            QPushButton#jogButton:enabled:hover {{
                background-color: #1b3850;
                border: 1px solid #2e9fc0;
                color: #e5f7ff;
            }}
            QPushButton#jogButton:enabled:pressed {{
                background-color: #12617a;
                border: 1px solid #39c3e3;
                color: white;
            }}
            QPushButton#jogButton:disabled {{
                background-color: #182431;
                color: #596777;
                border: 1px solid #263443;
            }}
            QPushButton#continuousJogButton {{
                background-color: #10342d;
                color: #9fe6c8;
                border: 1px solid #1e7159;
                border-radius: 9px;
                min-width: 40px;
                min-height: 40px;
                padding: 0px;
                font-size: 23px;
                font-weight: bold;
            }}
            QPushButton#continuousJogButton:enabled:hover {{
                background-color: #155443;
                border: 1px solid #35b989;
                color: white;
            }}
            QPushButton#continuousJogButton:enabled:pressed {{
                background-color: #1c805f;
                border: 1px solid #62e0ad;
                color: white;
            }}
            QPushButton#continuousJogButton:disabled {{
                background-color: #1b2928;
                color: #62766e;
                border: 1px solid #31433d;
            }}
            QLabel#continuousTitle {{
                color: #55d9a0;
                font-size: 8px;
                font-weight: bold;
                letter-spacing: 0.2px;
            }}
            QFrame#axisDivider {{
                background-color: #2b4055;
                border: none;
            }}
            QFrame#sliderCard {{
                background-color: #0d1925;
                border: 1px solid #2b4055;
                border-radius: 10px;
            }}
            QLabel#sliderTitle {{
                color: #91abc9;
                font-size: 10px;
                font-weight: bold;
                letter-spacing: 0.5px;
            }}
            QLabel#sliderValue {{
                color: #f3f6fa;
                font-size: 12px;
                font-weight: bold;
                font-family: Consolas;
            }}
            QLabel#sliderRange {{
                color: #8ea0b5;
                font-size: 9px;
            }}
            QSlider#velocitySlider::sub-page:horizontal,
            QSlider#distanceSlider::sub-page:horizontal {{
                background: #25b7df;
                border-radius: 3px;
            }}
            QSlider#velocitySlider::handle:horizontal,
            QSlider#distanceSlider::handle:horizontal {{
                background: #23b8e5;
                border: 1px solid #73d9f3;
                width: 16px;
                height: 16px;
                margin: -6px 0;
                border-radius: 8px;
            }}
        """)

        self.limpiar_area_trabajo()
        self.actualizar_puertos()
        self.actualizar_habilitacion()

        # Si la ventana pierde el foco mientras se mantiene una flecha,
        # cancelamos el jog para evitar que continúe accidentalmente.
        aplicacion = QApplication.instance()
        if aplicacion is not None:
            aplicacion.applicationStateChanged.connect(
                self.manejar_estado_aplicacion
            )
            aplicacion.installEventFilter(self)

    def eventFilter(self, objeto, evento):
        # Velocidad: pulsación inicial y repetición mientras se mantiene Y/Z.
        if evento.type() in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            if QApplication.activeWindow() is self and not self.isModal():
                foco = QApplication.focusWidget()
                campos_edicion = (QLineEdit, QTextEdit, QPlainTextEdit,
                                 QSpinBox, QDoubleSpinBox, QComboBox)
                if not isinstance(foco, campos_edicion):
                    texto_tecla = (evento.text() or '').lower()
                    tecla_vel = evento.key()
                    try:
                        tecla_nativa = evento.nativeVirtualKey()
                        scan_nativo = evento.nativeScanCode()
                    except Exception:
                        tecla_nativa, scan_nativo = -1, -1
                    es_z = (texto_tecla == 'z' or tecla_vel in (Qt.Key.Key_Z, 90, 122)
                            or tecla_nativa in (90, 122) or scan_nativo == 122)
                    es_y = (texto_tecla == 'y' or tecla_vel in (Qt.Key.Key_Y, 89, 121)
                            or tecla_nativa in (89, 121) or scan_nativo == 121)
                    clave_vel = 'z' if es_z else ('y' if es_y else None)
                    if clave_vel:
                        if evento.type() == QEvent.Type.KeyPress:
                            if not evento.isAutoRepeat() and self.tecla_velocidad_mantenida is None:
                                self.tecla_velocidad_mantenida = clave_vel
                                self.ajustar_velocidad_manual(+10 if clave_vel == 'z' else -10)
                                self.timer_repeticion_velocidad.start(450)  # pausa inicial: solo repite si se mantiene
                            return True
                        # KeyRelease: detener repetición; ignorar liberaciones auto-repeat.
                        if not evento.isAutoRepeat() and self.tecla_velocidad_mantenida == clave_vel:
                            self.timer_repeticion_velocidad.stop()
                            self.tecla_velocidad_mantenida = None
                        return True
        # Teclas de movimiento solo cuando la ventana principal esta activa.
        if evento.type() in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            if QApplication.activeWindow() is self and not self.isModal():
                foco = QApplication.focusWidget()
                # No interceptar teclas mientras se editan campos o texto.
                if not isinstance(foco, (QLineEdit, QTextEdit, QPlainTextEdit,
                                         QSpinBox, QDoubleSpinBox, QComboBox)):
                    tecla = evento.key()
                    if tecla in self.keyboard_jog_map:
                        if evento.type() == QEvent.Type.KeyPress:
                            if not evento.isAutoRepeat() and self.keyboard_jog_key is None:
                                direccion = self.keyboard_jog_map[tecla]
                                self.keyboard_jog_key = tecla
                                self.iniciar_jog_continuo(direccion, None)
                            return True
                        if (not evento.isAutoRepeat()
                                and self.keyboard_jog_key == tecla):
                            self.keyboard_jog_key = None
                            self.parar_jog_continuo()
                        return True
        return super().eventFilter(objeto, evento)

    def manejar_estado_aplicacion(self, estado):
        if estado != Qt.ApplicationState.ApplicationActive:
            self.timer_repeticion_velocidad.stop()
            self.tecla_velocidad_mantenida = None
            self.keyboard_jog_key = None
            if self.continuous_active:
                self.detener_jog_continuo("Movimiento continuo detenido al perder el foco")

    def actualizar_etiqueta_distancia(self, valor):
        milimetros = valor / 10.0
        self.etiqueta_distancia.setText(f"{milimetros:.1f}".replace(".", ",") + " mm")

    def _repetir_ajuste_velocidad(self):
        """Repite con pausa inicial y ritmo moderado mientras se mantiene Y o Z."""
        tecla = self.tecla_velocidad_mantenida
        if tecla == 'z':
            self.ajustar_velocidad_manual(+10)
        elif tecla == 'y':
            self.ajustar_velocidad_manual(-10)
        else:
            self.timer_repeticion_velocidad.stop()

    def ajustar_velocidad_manual(self, delta):
        """Ajusta una raya del indicador por acción, sincronizando valor y gráfico."""
        if hasattr(self, "velocidad"):
            # El indicador tiene 10 rayas repartidas entre 50 y 2000 mm/min.
            paso = 195 if delta > 0 else -195
            nuevo = max(50, min(2000, self.velocidad.value() + paso))
            self.velocidad.setValue(nuevo)

    def actualizar_etiqueta_velocidad(self, valor):
        self.etiqueta_velocidad.setText(f"{valor} mm/min")

    def crear_boton_jog(self, texto, simbolo=None):
        boton = QPushButton(simbolo if simbolo is not None else texto)
        boton.setObjectName("jogButton")
        boton.setMinimumSize(42, 42)
        boton.setEnabled(False)
        boton.pressed.connect(lambda t=texto: (self.diagnostico_wifi(f"BOTON-JOG pulsado {t}"), self.iniciar_jog(t)))
        boton.released.connect(lambda: (self.diagnostico_wifi(f"BOTON-JOG soltado {texto}"), self.cancelar_jog()))
        self.jog_buttons.append(boton)
        return boton

    def crear_boton_jog_continuo(self, direccion, simbolo):
        boton = QPushButton(simbolo)
        # Mismo tamaño que las flechas por pasos; verde para distinguir continuo.
        boton.setObjectName("continuousJogButton")
        boton.setMinimumSize(42, 42)
        boton.setEnabled(False)
        boton.pressed.connect(
            lambda d=direccion, b=boton: (self.diagnostico_wifi(f"BOTON-CONTINUO pulsado {d}"), self.iniciar_jog_continuo(d, b))
        )
        boton.released.connect(lambda d=direccion: (self.diagnostico_wifi(f"BOTON-CONTINUO soltado {d}"), self.parar_jog_continuo()))
        self.continuous_buttons.append(boton)
        return boton

    def actualizar_puertos(self):
        # El selector USB contiene exclusivamente puertos serie reales.
        # La conexión WiFi tiene su propio campo IP y no desplaza los COM.
        actual = self.combo_com.currentData()
        self.combo_com.clear()
        puertos = list(serial.tools.list_ports.comports())
        for puerto in puertos:
            self.combo_com.addItem(
                f"{puerto.device} - {puerto.description}", puerto.device
            )
        if actual:
            indice = self.combo_com.findData(actual)
            if indice >= 0:
                self.combo_com.setCurrentIndex(indice)
        if not puertos:
            self.combo_com.addItem("No se detectan puertos COM", "")

    def guardar_ip_fluidnc(self):
        """Guarda permanentemente la IP de FluidNC al terminar de editarla."""
        ip = self.edit_ip.text().strip()
        if ip:
            self.app_settings.setValue("fluidnc_ip", ip)
            self.app_settings.sync()

    def _poner_estado_boton_conectar(self, texto):
        """Actualiza el texto y color visual del botón de conexión."""
        self.boton_conectar.setText(texto)
        if texto == "DESCONECTAR":
            fondo, borde, hover = "#b32632", "#e45b66", "#cc3542"
        elif texto == "CANCELAR":
            fondo, borde, hover = "#b9820b", "#e6b849", "#d39a16"
        else:
            fondo, borde, hover = "#16834b", "#38b978", "#1ca35e"
        self.boton_conectar.setStyleSheet(
            f"QPushButton {{ background:{fondo}; color:white; border:1px solid {borde}; "
            "border-radius:7px; font-weight:bold; padding:5px; }}"
            f"QPushButton:enabled:hover {{ background:{hover}; }}"
            ' QPushButton[hoverV387="true"] { border:2px solid white; }'
        )

    def conectar_usb(self):
        self.limpiar_area_trabajo()
        if self.conexion_pendiente and self.serial_port is None:
            self.conexion_pendiente = False
            self.timer_conexion.stop()
            self.timer_apertura_com.stop()
            self._poner_estado_boton_conectar("CONECTAR")
            self.boton_conectar.setEnabled(True)
            self.indicador_usb.setText("WiFi: DESCONECTADO" if self.connection_mode == "WIFI" else "USB: DESCONECTADO")
            self.indicador_usb.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 800;")
            self.indicador_fluid.setText("FLUIDNC: CANCELADO")
            self.indicador_fluid.setStyleSheet(f"color: {ROJO};")
            self.aviso.setText("Apertura del puerto cancelada")
            return
        if self.serial_port and self.serial_port.is_open:
            self.timer_conexion.stop()
            self.timer_senal_wifi.stop()
            self.conexion_pendiente = False
            self.timer_estado.stop()
            self.timer_serie.stop()
            self.timer_supervision.stop()
            self.timer_guardar.stop()
            self.timer_lectura.stop()
            self.sd_timer.stop()
            self.sd_mode = None
            self.saving_settings = False
            self.reading_settings = False
            self.settings_loaded = False
            self.read_seen.clear()
            self.save_waiting_ack = False
            self.save_queue = []
            self.reading_settings = False
            self.settings_loaded = False
            try:
                if self.jog_active or self.continuous_active:
                    self.escribir_serie(b"\x85")
                self.serial_port.close()
            except Exception:
                pass
            self.serial_port = None
            self.jog_active = False
            self.continuous_active = False
            self.continuous_direction = None
            self.continuous_pressed_button = None
            self.continuous_waiting_move = False
            self.continuous_seen_jog = False
            self.machine_state = "DESCONECTADO"
            self.actualizar_indicador_cero_verificado(False)
            self.zero_all_on_connect_pending = False
            self.connected_since = None
            self.last_status_time = None
            self.last_wco = None
            self.status_query_pending = False
            self.status_query_sent_at = None
            self.last_status_snapshot = None
            self.ultima_wpos = None
            self.ultima_mpos = None
            self.ultima_coordenada_status_time = None
            self.ultima_posicion_trabajo = None
            self._poner_estado_boton_conectar("CONECTAR")
            self.indicador_usb.setText("WIFI/USB: DESCONECTADO")
            self.indicador_usb.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 800;")
            self.indicador_fluid.setText("FLUIDNC: ---")
            self.indicador_fluid.setStyleSheet(f"color: {ROJO};")
            self.pines_estado_conocido = False
            self.alarm_unlock_phase = None
            self.resetear_indicadores_pines()
            self.indicador_latido.setStyleSheet(
                f"color: {ROJO}; font-size: 20px; font-weight: bold;"
            )
            self.aviso.setText("Pendiente de conexión USB")
            self.inferior.setText("USB desconectado")
            self.actualizar_habilitacion()
            return

        if self.radio_wifi.isChecked():
            ip = self.edit_ip.text().strip()
            if not ip:
                self.aviso.setText("Introduce la dirección IP de FluidNC")
                return
            puerto = f"ws://{ip.rstrip('/')}/"
        else:
            puerto = self.combo_com.currentData()
            if not puerto:
                self.aviso.setText("No hay puerto COM seleccionado")
                return
        self.settings_loaded = False
        self.reading_settings = False
        self.saving_settings = False
        self.save_waiting_ack = False
        self.pines_estado_conocido = False
        self.alarm_unlock_phase = None
        self.resetear_indicadores_pines()
        self.buffer_serie = ""
        self.status_query_pending = False
        self.status_query_sent_at = None
        self.last_status_snapshot = None
        self.ultima_wpos = None
        self.ultima_mpos = None
        self.ultima_coordenada_status_time = None
        self.ultima_posicion_trabajo = None
        self.machine_state = "ESPERANDO"
        self.zero_all_on_connect_pending = True
        self.connected_since = time.monotonic()
        self.last_status_time = None
        self.last_wco = None
        self.conexion_pendiente = True
        self._poner_estado_boton_conectar("CANCELAR")
        self.boton_conectar.setEnabled(False)
        es_wifi = str(puerto).startswith(("ws://", "wss://"))
        self.connection_mode = "WIFI" if es_wifi else "USB"
        if es_wifi and hasattr(self, "consola_respuestas"):
            self.consola_respuestas.clear()
            self.diagnostico_wifi(f"INICIO destino={puerto}")
        self.indicador_usb.setText("WiFi: TinyBee" if es_wifi else f"USB: {puerto}")
        self.indicador_usb.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 800;")
        self.indicador_fluid.setText("FLUIDNC: ABRIENDO WEBSOCKET..." if es_wifi else "FLUIDNC: ABRIENDO PUERTO...")
        self.indicador_fluid.setStyleSheet(f"color: {AMARILLO};")
        self.aviso.setText("Abriendo WebSocket WiFi sin bloquear la interfaz..." if es_wifi else "Abriendo puerto serie sin bloquear la interfaz...")
        self.inferior.setText(f"Comprobando {puerto}")
        trabajador = TrabajadorConexionWiFi(puerto) if es_wifi else TrabajadorConexion(puerto)
        self.trabajador_conexion = trabajador
        trabajador.terminado.connect(
            lambda conexion, error, t=trabajador:
                self.finalizar_apertura_com(conexion, error, t)
        )
        # Si el driver no devuelve el control, abandonamos este intento y
        # dejamos la HMI lista para seleccionar otro COM.
        self.timer_apertura_com.start(4500 if es_wifi else 2500)
        trabajador.start()

    def timeout_apertura_com(self):
        if not self.conexion_pendiente or self.serial_port is not None:
            return
        self.conexion_pendiente = False
        self.timer_apertura_com.stop()
        self.timer_conexion.stop()
        self.timer_serie.stop()
        self.timer_estado.stop()
        self.timer_supervision.stop()
        self.serial_port = None
        self.connected_since = None
        self.last_status_time = None
        self.machine_state = "DESCONECTADO"
        self.zero_all_on_connect_pending = False
        self._poner_estado_boton_conectar("CONECTAR")
        self.boton_conectar.setEnabled(True)
        self.indicador_usb.setText("WiFi: DESCONECTADO" if self.connection_mode == "WIFI" else "USB: DESCONECTADO")
        self.indicador_usb.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 800;")
        self.indicador_fluid.setText("FLUIDNC: NO CONECTADO")
        self.indicador_fluid.setStyleSheet(f"color: {ROJO};")
        self.aviso.setText("La conexión no responde al abrirse. Intento cancelado; puedes elegir otro enlace.")
        self.inferior.setText("Conexión bloqueada o no disponible")
        # Se invalida el trabajador actual. Si termina más tarde, su callback
        # cerrará el puerto recibido sin tocar el nuevo intento.
        self.trabajador_conexion = None
        self.actualizar_habilitacion()

    def finalizar_apertura_com(self, conexion, error, trabajador):
        if trabajador is not self.trabajador_conexion:
            if conexion is not None:
                try:
                    conexion.close()
                except Exception:
                    pass
            return
        self.timer_apertura_com.stop()
        self.boton_conectar.setEnabled(True)
        self.trabajador_conexion = None
        if not self.conexion_pendiente:
            if conexion is not None:
                try:
                    conexion.close()
                except Exception:
                    pass
            self._poner_estado_boton_conectar("CONECTAR")
            return
        if error or conexion is None:
            self.conexion_pendiente = False
            self.serial_port = None
            self.connected_since = None
            self.zero_all_on_connect_pending = False
            self._poner_estado_boton_conectar("CONECTAR")
            self.indicador_usb.setText("WiFi: DESCONECTADO" if self.connection_mode == "WIFI" else "USB: DESCONECTADO")
            self.indicador_usb.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 800;")
            self.indicador_fluid.setText("FLUIDNC: NO CONECTADO")
            self.indicador_fluid.setStyleSheet(f"color: {ROJO};")
            self.aviso.setText(f"No se pudo abrir la conexión {self.connection_mode}: {error}")
            self.inferior.setText("Conexión cancelada")
            self.actualizar_habilitacion()
            return
        self.serial_port = conexion
        if self.connection_mode == "WIFI":
            self.diagnostico_wifi(f"CONEXION COMPLETADA puerto={type(conexion).__name__} open={getattr(conexion, 'is_open', None)}")
        if isinstance(conexion, ConexionFluidNCWebSocket):
            self.diagnostico_wifi("SOCKET objeto WebSocket conectado; lector RX activo")
            conexion.diagnostic_callback = lambda detalle: self.diagnostico_wifi("WS " + detalle)
        self._actualizar_botones_programa()
        self.timer_serie.start(5)
        self.timer_conexion.start(2500 if self.connection_mode == "WIFI" else 100)
        self.indicador_fluid.setText("FLUIDNC: ESPERANDO RESPUESTA...")
        self.aviso.setText("Comando ? enviado. Esperando respuesta inicial de FluidNC...")

    def timeout_conexion_fluidnc(self):
        if not self.conexion_pendiente:
            return
        self.conexion_pendiente = False
        self.timer_serie.stop()
        self.timer_estado.stop()
        self.timer_supervision.stop()
        try:
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()
        except Exception:
            pass
        self.serial_port = None
        self.connected_since = None
        self.last_status_time = None
        self.machine_state = "DESCONECTADO"
        self.zero_all_on_connect_pending = False
        self._poner_estado_boton_conectar("CONECTAR")
        self.indicador_usb.setText("USB: DESCONECTADO")
        self.indicador_usb.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 800;")
        self.indicador_fluid.setText("FLUIDNC: NO CONECTADO")
        self.indicador_fluid.setStyleSheet(f"color: {ROJO};")
        self.aviso.setText("NO SE PUDO CONECTAR CON FLUIDNC (sin respuesta inicial)")
        self.inferior.setText("Conexión cancelada: FluidNC no responde por el enlace seleccionado")
        self.actualizar_habilitacion()

    def diagnostico_wifi(self, mensaje):
        """Consola temporal y filtrada exclusivamente para diagnostico WiFi."""
        if getattr(self, "connection_mode", "USB") != "WIFI" or not hasattr(self, "consola_respuestas"):
            return
        marca = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self.consola_respuestas.appendPlainText(f"{marca}  WIFI  {mensaje}")

    def escribir_serie(self, datos, flush=True):
        """Escribe de forma serializada en el único puerto COM compartido."""
        puerto = self.serial_port
        if not puerto or not puerto.is_open:
            raise serial.SerialException("Puerto COM desconectado")
        with self.serial_write_lock:
            # Revalidar después de adquirir el bloqueo: el puerto puede haberse
            # cerrado mientras esta tarea esperaba su turno.
            if self.serial_port is not puerto or not puerto.is_open:
                raise serial.SerialException("El puerto COM ya no está disponible")
            _logger.debug("SERIE TX (%d bytes): %r", len(datos), datos[:120])
            # Registrar comandos G-code/textuales enviados. Se excluye '?' porque
            # es una consulta periódica de alta frecuencia y saturaría el historial.
            if self.connection_mode == "WIFI":
                try:
                    texto_tx = datos.decode("utf-8", errors="backslashreplace").strip()
                    self.diagnostico_wifi(f"TX-INTENTO len={len(datos)} texto={texto_tx!r} hex={datos.hex(' ')}")
                except Exception as exc:
                    self.diagnostico_wifi(f"TX-LOG ERROR {exc}")
            elif hasattr(self, "consola_respuestas"):
                try:
                    texto_tx = datos.decode("ascii", errors="strict").strip()
                    if texto_tx and texto_tx != "?" and all(ch.isprintable() for ch in texto_tx):
                        marca = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
                        self.consola_respuestas.appendPlainText(f"{marca}  TX  {texto_tx}")
                except Exception:
                    pass
            try:
                escritos = puerto.write(datos)
                self.diagnostico_wifi(f"TX-RESULTADO escritos={escritos}/{len(datos)}")
            except Exception as exc:
                self.diagnostico_wifi(f"TX-ERROR {type(exc).__name__}: {exc}")
                raise
            if escritos != len(datos):
                raise serial.SerialTimeoutException(
                    f"Escritura serie incompleta: {escritos}/{len(datos)} bytes"
                )
            if flush:
                puerto.flush()
            return escritos

    def enviar_consulta_estado(self):
        """Envía '?' sin acumular consultas; libera el bloqueo al recibir <...>."""
        if not self.serial_port or not self.serial_port.is_open:
            return
        ahora = time.monotonic()
        if self.status_query_pending:
            enviada = self.status_query_sent_at
            if enviada is not None and (ahora - enviada) < self.status_query_timeout:
                return
            # Si FluidNC no respondió durante 5 s, recuperar la consulta.
            self.status_query_pending = False
            self.status_query_sent_at = None
        try:
            self.escribir_serie(b"?")
            self.status_query_pending = True
            self.status_query_sent_at = ahora
        except Exception as error:
            self.status_query_pending = False
            self.status_query_sent_at = None
            self.aviso.setText(f"Error consultando estado: {error}")

    def solicitar_estado(self):
        # Durante el muestreo, la ventana de palpado usa la misma consulta protegida.
        if self.probe_active:
            return
        self.enviar_consulta_estado()

    def solicitar_estado_palpado(self):
        """Consulta realtime '?' para telemetría visual; no ordena movimiento."""
        if not self.probe_active:
            return
        self.enviar_consulta_estado()

    def actualizar_supervision(self):
        # Mostrar únicamente la diferencia MPos Z calculada al finalizar el muestreo.
        with self.probe_state_lock:
            delta_retirada = self.probe_state_data.get("mpos_z_delta")
            mensaje_palpado = str(self.probe_state_data.get("message", ""))
        # V2.61: pintar la variable original en un segundo lugar de la
        # pantalla principal para comparar visualmente ambas lecturas.
        # No se calcula, abs() ni se transforma el valor mostrado.
        if hasattr(self, "prueba_variable_retirada_z"):
            if delta_retirada is not None:
                self.prueba_variable_retirada_z.setText(
                    f"PRUEBA DIRECTA mpos_z_delta = {float(delta_retirada):+.4f} mm"
                )
            elif mensaje_palpado == "Preparando palpado" or mensaje_palpado.startswith("Punto "):
                self.prueba_variable_retirada_z.setText(
                    "PRUEBA DIRECTA mpos_z_delta = muestreo en curso…"
                )
            elif mensaje_palpado.startswith("DETENIDO:") or mensaje_palpado.startswith("Error"):
                self.prueba_variable_retirada_z.setText(
                    "PRUEBA DIRECTA mpos_z_delta = sin resultado válido"
                )

        if hasattr(self, "resultado_retirada_z"):
            if delta_retirada is not None:
                self.resultado_retirada_z.setText(
                    f"RESULTADO RETIRADA Z: {float(delta_retirada):+.3f} mm"
                )
                self.resultado_retirada_z.setStyleSheet(
                    "QLabel { background:#171b21; color:#70e0a0; border:1px solid #39865b; "
                    "border-radius:5px; padding:5px; font-size:13px; font-weight:800; }"
                )
            elif mensaje_palpado == "Preparando palpado" or mensaje_palpado.startswith("Punto "):
                self.resultado_retirada_z.setText("RESULTADO RETIRADA Z: muestreo en curso…")
            elif mensaje_palpado.startswith("DETENIDO:") or mensaje_palpado.startswith("Error"):
                self.resultado_retirada_z.setText("RESULTADO RETIRADA Z: sin resultado válido")

        # Mostrar por separado las coordenadas de trabajo (WPos) y máquina (MPos)
        # recibidas de FluidNC. No calcular una a partir de la otra en pantalla.
        main_wpos = self.ultima_wpos
        main_mpos = self.ultima_mpos
        # Liberar la protección únicamente cuando MPos Z cambie realmente:
        # así se ignoran informes WPos atrasados, pero el jog manual sigue vivo.
        if self.z_visual_lock_value is not None:
            if main_mpos is not None and len(main_mpos) > 2:
                if self.z_visual_lock_mpos is None:
                    self.z_visual_lock_mpos = float(main_mpos[2])
                elif abs(float(main_mpos[2]) - self.z_visual_lock_mpos) > 0.01:
                    self.z_visual_lock_value = None
                    self.z_visual_lock_mpos = None
        for index, axis in enumerate(("X", "Y", "Z")):
            if axis == "Z" and self.z_visual_lock_value is not None:
                display_value = float(self.z_visual_lock_value)
                self.wpos_main_labels[axis].setText(f"{display_value:+.3f}")
            elif main_wpos is not None and len(main_wpos) > index:
                display_value = float(main_wpos[index])
                self.wpos_main_labels[axis].setText(f"{display_value:+.3f}")
            else:
                self.wpos_main_labels[axis].setText("—")
        for axis_index, axis in enumerate(("X", "Y", "Z")):
            if main_mpos is not None and len(main_mpos) > axis_index:
                display_value = float(main_mpos[axis_index])
                self.mpos_main_labels[axis].setText(f"{display_value:+.3f}")
            else:
                self.mpos_main_labels[axis].setText("—")
        # V2.56: el color de la cifra WPos Z del panel principal refleja
        # la confirmación real de la referencia escrita por el palpado.
        z_reference_status = self.probe_state_data.get("z_reference_status", "idle")
        z_main_label = self.wpos_main_labels.get("Z")
        if z_main_label is not None:
            if z_reference_status == "success":
                z_color = "#f0c000"  # amarillo: FluidNC confirmó la WPos Z medida
            elif z_reference_status == "error":
                z_color = "#ff4040"  # rojo: escritura o verificación fallida
            else:
                z_color = "#e8edf2"  # blanco normal mientras no haya confirmación
            z_main_label.setStyleSheet(
                "font-family:Consolas,monospace;font-size:16px;"
                f"font-weight:bold;color:{z_color};background:#171b21;"
                "border:1px solid #566171;border-radius:5px;padding:5px;"
            )

        age_main = self.ultima_coordenada_status_time
        if age_main is not None:
            elapsed_main = max(0.0, time.monotonic() - age_main)
            self.wpos_main_status.setText(
                f"WPos · actualización hace {elapsed_main:.1f} s"
            )
        else:
            self.wpos_main_status.setText("Esperando coordenadas de FluidNC…")

        conectado = bool(self.serial_port and self.serial_port.is_open)
        if not conectado:
            return

        ahora = time.monotonic()
        sin_respuesta = (
            self.last_status_time is None
            or (ahora - self.last_status_time) > 2.0
        )
        en_alarma = self.machine_state.lower().startswith(("alarm", "error"))

        if en_alarma:
            self.indicador_fluid.setText("FLUIDNC: ALARMA")
            self.indicador_fluid.setStyleSheet(f"color: {ROJO};")
            self.indicador_latido.setStyleSheet(
                f"color: {ROJO}; font-size: 20px; font-weight: bold;"
            )
        elif sin_respuesta:
            self.indicador_fluid.setText("FLUIDNC: SIN RESPUESTA")
            self.indicador_fluid.setStyleSheet(f"color: {ROJO};")
            if self.pines_estado_conocido:
                self.pines_estado_conocido = False
                self.resetear_indicadores_pines()
            self.indicador_latido.setStyleSheet(
                f"color: {ROJO}; font-size: 20px; font-weight: bold;"
            )
        else:
            self.indicador_fluid.setText("FLUIDNC: CONECTADO")
            self.indicador_fluid.setStyleSheet(f"color: {AMARILLO};")
            self.latido_on = not self.latido_on
            color = VERDE if self.latido_on else "#238f58"
            self.indicador_latido.setStyleSheet(
                f"color: {color}; font-size: 20px; font-weight: bold;"
            )

    def leer_serie(self):
        if not self.serial_port or not self.serial_port.is_open:
            return
        try:
            datos = self.serial_port.read(512)
            if not datos:
                return
            self.buffer_serie += datos.decode("utf-8", errors="replace")
            while "\n" in self.buffer_serie:
                linea, self.buffer_serie = self.buffer_serie.split("\n", 1)
                linea = linea.strip()
                if not linea:
                    continue
                # Captura de mensajes de alarma independientes de los informes <...>.
                # FluidNC puede anunciar alarmas como ALARM:n o [MSG:...ALARM...]
                # sin que el programa deba esperar a que el indicador se refresque.
                linea_alarm_upper = linea.upper()
                alarma_independiente = (linea_alarm_upper.startswith("ALARM:") or
                    (linea_alarm_upper.startswith("[MSG:") and "ALARM:" in linea_alarm_upper))
                if alarma_independiente:
                    self.machine_state = "Alarm"
                    self.aviso.setText(f"ALARMA FluidNC: {linea[:160]}")
                    self.indicador_fluid.setText("FLUIDNC: ALARMA")
                    self.indicador_fluid.setStyleSheet(f"color: {ROJO};")
                    self.actualizar_habilitacion()
                # Diagnóstico: mensajes espontáneos, estados y alarmas.
                if self.connection_mode == "WIFI":
                    self.diagnostico_wifi(f"RX {linea!r}")
                elif hasattr(self, "consola_respuestas"):
                    marca = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    self.consola_respuestas.appendPlainText(f"{marca}  RX  {linea}")
                # Durante el palpado, el lector serie único entrega las respuestas
                # de movimiento al trabajador. No se duplican ni se pierden ACK/PRB.
                if self.probe_active and linea.startswith("[PRB:"):
                    self.probe_report_queue.put(linea)
                    continue
                if (self.probe_active or self.z_reference_command_active) and (
                        linea.lower() == "ok" or linea.lower().startswith(("error:", "alarm:"))):
                    self.probe_reply_queue.put(linea)
                    continue
                # No mostrar el tráfico automático de estado en la consola.
                # Solo se presenta la respuesta al último comando escrito por el usuario.
                if self.consola_comando_pendiente and hasattr(self, "consola_respuestas"):
                    if (linea.lower() == "ok" or linea.lower().startswith(("error:", "alarm:"))
                            or (linea.startswith("<") and "|" in linea)):
                        self.consola_comando_pendiente = False
                        if self.serial_port and self.serial_port.is_open:
                            self.timer_estado.start(100)
                if linea.startswith("<") and "|" in linea:
                    self.procesar_estado(linea)
                elif self.alarm_unlock_phase == "wait_ok" and linea.lower() == "ok":
                    # Commander: esperar el ACK de $X antes de consultar el estado.
                    self.alarm_unlock_phase = "wait_idle"
                    self.alarm_unlock_checks = 0
                    self.aviso.setText("FluidNC aceptó $X. Comprobando estado...")
                    self.escribir_serie(b"?")
                    self.serial_port.flush()
                elif self.alarm_unlock_phase == "wait_ok" and linea.lower().startswith(("error:", "alarm:")):
                    self.alarm_unlock_phase = None
                    self.timer_estado.start(100)
                    self.aviso.setText(f"FluidNC no aceptó $X: {linea[:120]}")
                elif self.pc_stream_active and linea.lower() == "ok":
                    # Cada línea queda confirmada antes de enviar la siguiente.
                    self.pc_stream_waiting = False
                    self.pc_stream_timer.stop()
                    # Al ejecutar desde el PC, FluidNC no proporciona Ln del
                    # archivo anfitrión. Usamos el índice de la línea original
                    # que acaba de recibir OK para actualizar el dibujo.
                    # La vista pinta en amarillo los segmentos de esa línea y
                    # los anteriores, conservando la geometría y el grosor 1 px.
                    if hasattr(self, "track_plot"):
                        self.track_plot.actualizar_progreso(self.pc_stream_index + 1)
                    if getattr(self, "workspace_main_plot", None) is not None:
                        self.workspace_main_plot.actualizar_progreso(self.pc_stream_index + 1)
                    self.actualizar_progreso_pc()
                    # En HOLD esperamos a que termine la orden que ya estaba
                    # en curso; no se encola otra hasta que el usuario reanude.
                    if self.pc_stream_single_step:
                        self.pc_stream_paused = True
                        self.pc_stream_timer.stop()
                        if hasattr(self, "gcode_step_button"):
                            self.gcode_step_button.setEnabled(True)
                        if hasattr(self, "gcode_step_status"):
                            self.gcode_step_status.setText(
                                f"Bloque {self.pc_stream_index} ejecutado. Pulsa PASO A PASO para continuar."
                            )
                    elif not self.pc_stream_paused:
                        self.enviar_siguiente_linea_pc()
                elif self.pc_stream_active and linea.lower().startswith(("error:", "alarm:")):
                    self.detener_stream_pc(f"FluidNC rechazó la línea {self.pc_stream_index}: {linea}")
                elif self.sd_mode:
                    self.procesar_respuesta_sd(linea)
                elif self.zero_pending_axis and linea.lower() == "ok":
                    eje = self.zero_pending_axis
                    self.zero_pending_axis = None
                    if eje == "XYZ":
                        # El OK confirma que FluidNC aceptó G10, pero aún falta
                        # verificar la coordenada de trabajo con un informe nuevo.
                        self.zero_verify_pending = "XYZ"
                        mensaje = "ZERO ALL aceptado. Comprobando coordenadas de trabajo..."
                        self.aviso.setText(mensaje)
                        if hasattr(self, "consola_respuestas"):
                            self.consola_respuestas.appendPlainText("[ZERO ALL] " + mensaje)
                        self.escribir_serie(b"?")
                        self.serial_port.flush()
                        # Mantener consultas periódicas mientras esperamos la
                        # confirmación real de las coordenadas de trabajo.
                        # No damos por fallida la operación por tardar más de 3 s.
                        self.timer_estado.start(250)
                    else:
                        self.aviso.setText(f"FluidNC confirmó la orden de cero de trabajo {eje}")
                elif self.zero_pending_axis and linea.lower().startswith(("error:", "alarm:")):
                    eje = self.zero_pending_axis
                    self.zero_pending_axis = None
                    self.aviso.setText(f"FluidNC rechazó el cero {eje}: {linea[:100]}")
                elif self.saving_settings:
                    self.procesar_respuesta_guardado(linea)
                elif self.reading_settings:
                    self.procesar_ajuste(linea)
                elif self.sd_run_pending and linea.lower() == "ok":
                    self.sd_run_acknowledged = True
                    if hasattr(self, "track_hint"):
                        self.track_hint.setText("FluidNC ha aceptado RUN. Esperando confirmación de movimiento…")
                elif self.sd_run_pending and linea.lower().startswith(("error:", "alarm:")):
                    self.sd_run_pending = False
                    self.sd_run_acknowledged = False
                    if hasattr(self, "track_hint"):
                        self.track_hint.setText(f"FluidNC no ha iniciado el archivo: {linea[:140]}")
                else:
                    self.inferior.setText(linea[:140])
        except Exception as error:
            self.aviso.setText(f"Error de comunicación: {error}")

    def procesar_estado(self, linea):
        self.last_status_time = time.monotonic()
        self.last_status_line = linea
        self.status_query_pending = False
        self.status_query_sent_at = None
        if self.conexion_pendiente:
            self.conexion_pendiente = False
            self.timer_conexion.stop()
            self._poner_estado_boton_conectar("DESCONECTAR")
            self.indicador_usb.setStyleSheet("color: #ffffff; font-size: 12px; font-weight: 800;")
            self.indicador_fluid.setText("FLUIDNC: CONECTADO")
            self.indicador_fluid.setStyleSheet(f"color: {VERDE};")
            self.aviso.setText("FluidNC conectado correctamente")
            self.inferior.setText("Conectado a FluidNC")
            self.timer_estado.start(100)
            self.timer_supervision.start(250)
            # V3.68: señal WiFi solo después de conexión confirmada.
            self.timer_senal_wifi.start()
            # V3.54: reset software automático una sola vez tras la primera
            # confirmación de conexión. Se conserva el botón manual SOFT RESET.
            # El pequeño retraso permite completar la inicialización de conexión.
            QTimer.singleShot(800, self.soft_reset)
        self.actualizar_pines_desde_estado(linea)
        try:
            self.machine_state = linea.split("|", 1)[0].replace("<", "")
            self.procesar_estado_cancelacion_pc()
            if self.alarm_unlock_phase == "wait_idle":
                if self.machine_state == "Idle":
                    self.alarm_unlock_phase = None
                    self.timer_estado.start(100)
                    if self.emergency_input_active:
                        self.aviso.setText(
                            "FluidNC está en IDLE, pero la entrada de emergencia Pn:E sigue activa. "
                            "Libera la seta; los movimientos permanecen bloqueados."
                        )
                    else:
                        self.aviso.setText(
                            "Alarma desbloqueada: FluidNC confirma IDLE y la entrada E está liberada. "
                            "La seta física no se rearma."
                        )
                elif self.machine_state.lower().startswith(("alarm", "error")):
                    self.alarm_unlock_checks += 1
                    if self.alarm_unlock_checks >= 12:
                        self.alarm_unlock_phase = None
                        self.timer_estado.start(100)
                        self.aviso.setText(
                            f"FluidNC continúa en {self.machine_state}. No se ha desbloqueado; "
                            "comprueba y libera la seta."
                        )
                    else:
                        # La primera consulta tras $X puede devolver Alarm todavía.
                        # Repetimos '?' como hizo Commander hasta obtener el estado actualizado.
                        QTimer.singleShot(300, self.consultar_estado_desbloqueo)
            if (self.zero_all_on_connect_pending
                    and self.machine_state == "Idle"
                    and self.serial_port and self.serial_port.is_open):
                # G10 L20 fija la posición actual como cero de trabajo G54.
                # No mueve motores ni altera las coordenadas de máquina.
                self.actualizar_indicador_cero_verificado(False)
                self.zero_pending_axis = "XYZ"
                self.zero_verify_started_at = time.monotonic()
                self.zero_wait_message_shown = False
                self.escribir_serie(b"G10 L20 P0 X0 Y0 Z0\n")
                self.serial_port.flush()
                self.zero_all_on_connect_pending = False
                self.aviso.setText("Enviando puesta a cero X, Y y Z...")
                self.timer_estado.start(250)
            if hasattr(self, "track_hint") and self.sd_run_pending:
                estado = self.machine_state.lower()
                if estado.startswith("run"):
                    self.sd_run_pending = False
                    self.track_hint.setText("Programa en ejecución. Coordenadas actualizándose desde FluidNC.")
                elif estado.startswith(("alarm", "error")):
                    self.sd_run_pending = False
                    self.track_hint.setText(f"FluidNC ha detenido el inicio: {self.machine_state}")
            # No sobrescribir la indicación de alarma con "conectado".
            # El estado de máquina recibido es la autoridad para el indicador.
            if self.machine_state.lower().startswith(("alarm", "error")):
                self.indicador_fluid.setText("FLUIDNC: ALARMA")
                self.indicador_fluid.setStyleSheet(f"color: {ROJO};")
            else:
                self.indicador_fluid.setText("FLUIDNC: CONECTADO")
                self.indicador_fluid.setStyleSheet(f"color: {AMARILLO};")
            self.actualizar_habilitacion()

            # Igual que la HMI V182: conservar el último WCO recibido.
            # FluidNC no siempre incluye WCO en todos los informes de estado.
            campos_estado = {}
            for parte in linea.strip("<>").split("|"):
                if ":" in parte:
                    clave, valor = parte.split(":", 1)
                    campos_estado[clave] = valor

            # Conservar una instantánea independiente para el registro del palpado.
            # FluidNC puede omitir WPos o WCO en informes sucesivos.
            snapshot = {"state": self.machine_state, "timestamp": time.monotonic(), "raw_line": linea}
            for nombre in ("WPos", "MPos", "WCO"):
                if nombre in campos_estado:
                    try:
                        vals = [float(v) for v in campos_estado[nombre].split(",")[:3]]
                        if len(vals) == 3 and all(math.isfinite(v) for v in vals):
                            snapshot[nombre] = vals
                    except (ValueError, TypeError):
                        pass
            previous_snapshot = self.last_status_snapshot or {}
            for nombre in ("WPos", "MPos", "WCO"):
                if nombre not in snapshot and nombre in previous_snapshot:
                    snapshot[nombre] = list(previous_snapshot[nombre])
            self.last_status_snapshot = snapshot

            if "WCO" in campos_estado:
                try:
                    wco = [float(v) for v in campos_estado["WCO"].split(",")[:3]]
                    if len(wco) == 3 and all(math.isfinite(v) for v in wco):
                        self.last_wco = wco
                        self.last_wco_update_time = time.monotonic()
                except (ValueError, TypeError):
                    pass

            # Verificación ZERO ALL siguiendo el modelo del programa original G-PCB:
            # su receptor conserva el último WCO recibido y calcula WPos=MPos-WCO
            # cuando FluidNC omite WPos en informes posteriores.
            if self.zero_verify_pending == "XYZ":
                wpos_verificada = None
                origen_verificacion = None
                try:
                    if "WPos" in campos_estado:
                        vals = [float(v) for v in campos_estado["WPos"].split(",")[:3]]
                        if len(vals) == 3 and all(math.isfinite(v) for v in vals):
                            wpos_verificada = vals
                            origen_verificacion = "WPos directa de FluidNC"
                    elif ("MPos" in campos_estado and self.last_wco is not None
                          and self.zero_verify_started_at is not None
                          and self.last_wco_update_time is not None
                          and self.last_wco_update_time >= self.zero_verify_started_at):
                        mvals = [float(v) for v in campos_estado["MPos"].split(",")[:3]]
                        if len(mvals) == 3 and all(math.isfinite(v) for v in mvals):
                            wpos_verificada = [m - w for m, w in zip(mvals, self.last_wco)]
                            origen_verificacion = "MPos − último WCO comunicado tras ZERO ALL"
                except (ValueError, TypeError):
                    pass

                if wpos_verificada is not None:
                    self.zero_verify_pending = None
                    self.zero_verify_started_at = None
                    self.zero_wait_message_shown = False
                    if all(abs(v) <= 0.005 for v in wpos_verificada):
                        self.actualizar_indicador_cero_verificado(True)
                        mensaje = ("ZERO ALL VERIFICADO: WPos X/Y/Z = "
                                   + ", ".join(f"{v:+.3f}" for v in wpos_verificada)
                                   + f" mm ({origen_verificacion}).")
                        prefijo = "[ZERO ALL] "
                    else:
                        self.actualizar_indicador_cero_verificado(False)
                        mensaje = ("ATENCIÓN: FluidNC aceptó ZERO ALL, pero la posición de trabajo es "
                                   + ", ".join(f"{v:+.3f}" for v in wpos_verificada)
                                   + f" mm ({origen_verificacion}). No está a cero.")
                        prefijo = "[ZERO ALL] "
                    self.aviso.setText(mensaje)
                    if hasattr(self, "consola_respuestas"):
                        self.consola_respuestas.appendPlainText(prefijo + mensaje)
                else:
                    # No cerrar la comprobación por informes incompletos.
                    # Consultamos cada 250 ms y seguimos esperando incluso si
                    # pasan 3 segundos: sin confirmación no se colorea en amarillo.
                    transcurrido = (time.monotonic() - self.zero_verify_started_at
                                    if self.zero_verify_started_at is not None else 0.0)
                    if transcurrido >= 3.0:
                        mensaje = ("ZERO ALL aceptado. Seguimos esperando confirmación de FluidNC "
                                   "(más de 3 s); los ejes aún NO están verificados.")
                    else:
                        mensaje = ("ZERO ALL aceptado. Esperando confirmación de FluidNC "
                                   "para verificar X, Y y Z...")
                    self.aviso.setText(mensaje)
                    if hasattr(self, "consola_respuestas"):
                        if not getattr(self, "zero_wait_message_shown", False):
                            self.consola_respuestas.appendPlainText("[ZERO ALL] " + mensaje)
                            self.zero_wait_message_shown = True

            # Si la posición de trabajo deja de estar a cero, la marca amarilla
            # se retira automáticamente: ya no puede considerarse vigente.
            if self.zero_verified and "WPos" in campos_estado:
                try:
                    current_wpos = [float(v) for v in campos_estado["WPos"].split(",")[:3]]
                    if len(current_wpos) == 3 and any(abs(v) > 0.005 for v in current_wpos):
                        self.actualizar_indicador_cero_verificado(False)
                except (ValueError, TypeError):
                    self.actualizar_indicador_cero_verificado(False)
            if self.zero_verified and self.machine_state.lower().startswith(("alarm", "error")):
                self.actualizar_indicador_cero_verificado(False)

            # Guardar por separado las coordenadas recibidas de FluidNC.
            # Si el informe no incluye WPos pero sí MPos y conocemos WCO,
            # reconstruir WPos = MPos - WCO. No mostrar WCO como si fuera WPos.
            valores_estado = {}
            for field_name, attr_name in (("WPos", "ultima_wpos"), ("MPos", "ultima_mpos")):
                if field_name in campos_estado:
                    try:
                        raw_values = [
                            float(v) for v in campos_estado[field_name].split(",")[:3]
                        ]
                        if len(raw_values) == 3 and all(math.isfinite(v) for v in raw_values):
                            valores_estado[field_name] = raw_values
                            setattr(self, attr_name, raw_values)
                            self.ultima_coordenada_status_time = time.monotonic()
                    except (ValueError, TypeError):
                        pass

            if "WPos" not in valores_estado and "MPos" in valores_estado and self.last_wco is not None:
                # FluidNC puede omitir WPos: reconstruirla desde MPos - WCO.
                self.ultima_wpos = [
                    m - w for m, w in zip(valores_estado["MPos"], self.last_wco)
                ]
                self.ultima_coordenada_status_time = time.monotonic()
            elif "MPos" not in valores_estado and "WPos" in valores_estado and self.last_wco is not None:
                # También reconstruir MPos cuando FluidNC solo informa WPos.
                self.ultima_mpos = [
                    wpos + wco for wpos, wco in zip(valores_estado["WPos"], self.last_wco)
                ]
                self.ultima_coordenada_status_time = time.monotonic()

            datos = None
            if "WPos" in campos_estado:
                datos = campos_estado["WPos"]
            elif "MPos" in campos_estado:
                try:
                    mpos = [float(v) for v in campos_estado["MPos"].split(",")[:3]]
                    if len(mpos) == 3 and all(math.isfinite(v) for v in mpos):
                        if self.last_wco is not None:
                            datos = ",".join(
                                str(m - w) for m, w in zip(mpos, self.last_wco)
                            )
                        else:
                            # Si FluidNC aún no ha enviado WCO, mostrar MPos
                            # provisionalmente en vez de dejar las coordenadas congeladas.
                            datos = ",".join(str(v) for v in mpos)
                except (ValueError, TypeError):
                    datos = None

            if datos:
                try:
                    self.ultima_posicion_trabajo = [float(v) for v in datos.split(",")[:3]]
                except (ValueError, TypeError):
                    pass
            if hasattr(self, "coord_main_labels"):
                self.actualizar_vista_coordenadas()

            if hasattr(self, "track_info") and "SD" in campos_estado:
                sd_info = campos_estado["SD"].split(",", 1)[0]
                self.track_info.setText(
                    f"SEGUIMIENTO DE G-CODE: {self.tracking_filename}    LÍNEA: En ejecución    AVANCE SD: {sd_info}%"
                )

            if hasattr(self, "track_plot"):
                try:
                    linea_gcode = int(campos_estado.get("Ln", "0"))
                except (ValueError, TypeError):
                    linea_gcode = 0
                posicion_plot = None
                if datos:
                    try:
                        coords_plot = [float(v) for v in datos.split(",")[:2]]
                        if len(coords_plot) == 2:
                            posicion_plot = (coords_plot[0], coords_plot[1])
                    except (ValueError, TypeError):
                        pass
                self.track_plot.actualizar_progreso(linea_gcode, posicion_plot)
            if getattr(self, "workspace_main_plot", None) is not None:
                try:
                    linea_gcode = int(campos_estado.get("Ln", "0"))
                except (ValueError, TypeError):
                    linea_gcode = 0
                posicion_plot = None
                if datos:
                    try:
                        coords_plot = [float(v) for v in datos.split(",")[:2]]
                        if len(coords_plot) == 2:
                            posicion_plot = (coords_plot[0], coords_plot[1])
                    except (ValueError, TypeError):
                        pass
                self.workspace_main_plot.actualizar_progreso(linea_gcode, posicion_plot)

            if datos:
                try:
                    valores = [float(v) for v in datos.split(",")[:3]]
                    if len(valores) == 3 and all(math.isfinite(v) for v in valores):
                        for idx, (eje, valor) in enumerate(zip(("X", "Y", "Z"), valores)):
                            self.posiciones[eje].setText(f"{valor:.3f}")
                            valor_programa = valor
                            if self.pc_program_origin_active and self.pc_stream_start_pos is not None and idx < len(self.pc_stream_start_pos):
                                valor_programa = valor - self.pc_stream_start_pos[idx]
                            if hasattr(self, "track_coords") and eje in self.track_coords:
                                self.track_coords[eje].setText(f"{valor_programa:.3f}")
                except (ValueError, TypeError):
                    pass
            self.inferior.setText(f"FluidNC · {self.machine_state}")
            self.aviso.setText(f"Estado recibido: {self.machine_state}")

            if self.continuous_active:
                if self.machine_state.lower().startswith(("alarm", "error")):
                    self.detener_jog_continuo(
                        f"Movimiento continuo cancelado: {self.machine_state}"
                    )
                elif self.machine_state == "Jog":
                    self.continuous_seen_jog = True
                elif (self.machine_state == "Idle"
                      and self.continuous_waiting_move
                      and self.continuous_seen_jog):
                    # Ha terminado el tramo acotado. Si se sigue manteniendo
                    # la flecha, se envía otro tramo; nunca se acumula una cola
                    # larga de órdenes de movimiento.
                    self.continuous_waiting_move = False
                    self.continuous_seen_jog = False
                    QTimer.singleShot(35, self.enviar_siguiente_tramo_continuo)

            # El retorno a cero termina únicamente cuando FluidNC confirma
            # que ha entrado en Jog y después vuelve a Idle.
            if self.return_zero_active:
                if self.machine_state.lower().startswith(("alarm", "error")):
                    eje = self.return_zero_axis or "?"
                    self.return_zero_active = False
                    self.return_zero_seen_jog = False
                    self.return_zero_axis = None
                    self.jog_active = False
                    self.aviso.setText(
                        f"Retorno a cero {eje} interrumpido: {self.machine_state}"
                    )
                elif self.machine_state == "Jog":
                    self.return_zero_seen_jog = True
                elif self.machine_state == "Idle" and self.return_zero_seen_jog:
                    eje = self.return_zero_axis or "?"
                    self.return_zero_active = False
                    self.return_zero_seen_jog = False
                    self.return_zero_axis = None
                    self.jog_active = False
                    self.aviso.setText(f"Eje {eje} ha regresado a cero")

            self.actualizar_habilitacion()
        except (ValueError, IndexError):
            self.inferior.setText("Estado recibido · " + linea[:100])

    def enviar_prueba_g92_z2(self):
        """Asigna Z2 a la posición actual, sin ordenar movimiento del eje."""
        if not (self.serial_port and self.serial_port.is_open):
            self.consola_respuestas.appendPlainText("[ERROR] USB desconectado; no se envió G92 Z2")
            return
        try:
            self.timer_estado.stop()
            self.consola_comando_pendiente = True
            self.consola_respuestas.appendPlainText(">> G92 Z2")
            self.escribir_serie(b"G92 Z2\n")
        except Exception as error:
            self.consola_comando_pendiente = False
            self.timer_estado.start(100)
            self.consola_respuestas.appendPlainText(f"[ERROR] No se pudo enviar G92 Z2: {error}")

    def abrir_consola_ampliada(self):
        """Muestra el historial completo de la consola en una ventana legible."""
        if self.ventana_consola_ampliada is not None:
            self.ventana_consola_ampliada.show()
            self.ventana_consola_ampliada.raise_()
            self.ventana_consola_ampliada.activateWindow()
            return
        dialogo = QDialog(self)
        dialogo.setWindowTitle("AUTOLEVELER PCB · Consola FluidNC ampliada")
        dialogo.resize(1050, 700)
        dialogo.setMinimumSize(700, 450)
        dialogo.setStyleSheet("QDialog{background:#20242b;color:#e5e9ef;} QPushButton{font-size:13px;font-weight:bold;padding:9px 20px;}")
        layout = QVBoxLayout(dialogo)
        texto = QPlainTextEdit()
        texto.setReadOnly(True)
        texto.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        # Tipografía ligera para que los caracteres no se vean densos o pastosos.
        fuente_consola = QFont("Cascadia Mono", 14)
        fuente_consola.setWeight(QFont.Weight.Light)
        texto.setFont(fuente_consola)
        texto.setStyleSheet("QPlainTextEdit{background:#111820;color:#e5e9ef;border:1px solid #566171;border-radius:6px;font-family:'Cascadia Mono Light','Cascadia Mono','Consolas',monospace;font-size:14pt;font-weight:300;padding:8px;}")
        texto.setPlainText(self.consola_respuestas.toPlainText())
        texto.moveCursor(texto.textCursor().MoveOperation.End)
        layout.addWidget(texto, 1)
        fila = QHBoxLayout()
        fila.addStretch()
        copiar = QPushButton("COPIAR TODO")
        cerrar = QPushButton("CERRAR")
        # Botones de consola uniformes: mismo tamaño, colores diferenciados
        # y contorno blanco al pasar el cursor.
        estilo_botones_consola = (
            "QPushButton{font-size:13px;font-weight:bold;padding:9px 20px;"
            "min-width:180px;min-height:44px;border-radius:7px;}"
            "QPushButton:hover{border:2px solid #ffffff;}"
        )
        copiar.setStyleSheet(estilo_botones_consola +
            "QPushButton{background:#174D3B;color:white;border:1px solid #28664F;}"
            "QPushButton:hover{background:#20664E;border:2px solid #ffffff;}")
        cerrar.setStyleSheet(estilo_botones_consola +
            "QPushButton{background:#8F3038;color:white;border:1px solid #B64B53;}"
            "QPushButton:hover{background:#A83A43;border:2px solid #ffffff;}")
        copiar.clicked.connect(lambda: QApplication.clipboard().setText(texto.toPlainText()))
        cerrar.clicked.connect(dialogo.accept)
        fila.addWidget(copiar)
        fila.addWidget(cerrar)
        layout.addLayout(fila)
        timer = QTimer(dialogo)
        timer.setInterval(300)
        def actualizar_texto():
            contenido = self.consola_respuestas.toPlainText()
            if texto.toPlainText() != contenido:
                cursor = texto.textCursor()
                estaba_al_final = cursor.position() >= max(0, len(texto.toPlainText()) - 2)
                texto.setPlainText(contenido)
                if estaba_al_final:
                    texto.moveCursor(texto.textCursor().MoveOperation.End)
        timer.timeout.connect(actualizar_texto)
        timer.start()
        dialogo.finished.connect(lambda _=0: setattr(self, "ventana_consola_ampliada", None))
        dialogo.finished.connect(timer.stop)
        self.ventana_consola_ampliada = dialogo
        dialogo.show()

    def enviar_comando_consola(self):
        """Envía un comando escrito por el usuario y muestra la respuesta serie."""
        comando = self.entrada_comando.text().strip()
        if not comando:
            return
        if not (self.serial_port and self.serial_port.is_open):
            self.consola_respuestas.appendPlainText("[ERROR] USB desconectado")
            return
        try:
            # Pausar las consultas automáticas para no mezclar sus respuestas
            # con la contestación del comando manual.
            self.timer_estado.stop()
            self.consola_comando_pendiente = True
            self.consola_respuestas.appendPlainText(f">> {comando}")
            self.escribir_serie((comando + "\n").encode("utf-8"))
            self.serial_port.flush()
            self.entrada_comando.clear()
        except Exception as error:
            self.consola_comando_pendiente = False
            self.timer_estado.start(100)
            self.consola_respuestas.appendPlainText(f"[ERROR] {error}")

    def soft_reset(self):
        """Envía Ctrl+X (0x18); en WiFi se transmite explícitamente como mensaje WebSocket TEXT."""
        try:
            puerto = self.serial_port
            if not puerto or not getattr(puerto, "is_open", False):
                raise serial.SerialException("No hay conexión activa")

            if self.connection_mode == "WIFI" and isinstance(puerto, ConexionFluidNCWebSocket):
                # Ctrl+X es un carácter realtime/control: enviar el byte 0x18 directamente
                # por el WebSocket activo, sin convertirlo en G-code ni añadir newline.
                with self.serial_write_lock:
                    if self.serial_port is not puerto or not puerto.is_open:
                        raise serial.SerialException("El WebSocket ya no está disponible")
                    with puerto._send_lock:
                        puerto.ws.send("\x18", opcode=websocket.ABNF.OPCODE_TEXT)
                self.diagnostico_wifi("SOFT RESET WiFi TX Ctrl+X / byte 0x18 enviado directamente por WebSocket TEXT")
            else:
                # Transporte USB/COM: byte raw, sin terminador de línea.
                self.escribir_serie(b"\x18", flush=True)

            self.aviso.setText("SOFT RESET enviado (Ctrl+X / 0x18).")
            _logger.info("SOFT RESET Ctrl+X enviado por transporte %s", self.connection_mode)
        except Exception as error:
            self.aviso.setText(f"No se pudo enviar SOFT RESET: {error}")
            _logger.exception("Error enviando SOFT RESET")

    def quitar_alarma(self):
        """Reproduce la secuencia serie observada en Commander: $X, ok y ?."""
        if not (self.serial_port and self.serial_port.is_open):
            self.aviso.setText("No se puede enviar $X: USB desconectado.")
            return
        if self.alarm_unlock_phase is not None:
            self.aviso.setText("Ya hay una operación de desbloqueo en curso.")
            return
        try:
            # Pausar las consultas periódicas para que no se intercalen con la
            # secuencia de desbloqueo capturada con el sniffer de Commander.
            self.timer_estado.stop()
            self.alarm_unlock_phase = "wait_ok"
            self.escribir_serie(b"$X\n")
            self.serial_port.flush()
            self.aviso.setText("Enviado $X. Esperando respuesta de FluidNC...")
        except Exception as error:
            self.alarm_unlock_phase = None
            self.timer_estado.start(100)
            self.aviso.setText(f"Error al enviar $X: {error}")

    def estilo_boton_quitar_alarma(self, en_alarma):
        if en_alarma:
            return (
                "QPushButton { background:#a52b35; color:white; border:1px solid #e15b64; "
                "border-radius:7px; font-weight:bold; padding:5px; }"
                "QPushButton:enabled:hover { background:#c83a45; }"
                "QPushButton:disabled { background:#343b45; color:#8993a0; border-color:#505966; }"
            )
        return (
            "QPushButton { background:#3b424c; color:#e5e9ef; border:1px solid #596372; "
            "border-radius:7px; font-weight:bold; padding:5px; }"
            "QPushButton:enabled:hover { background:#4a5360; }"
            "QPushButton:disabled { background:#343b45; color:#8993a0; border-color:#505966; }"
        )

    def _actualizar_botones_programa(self):
        """Habilita los controles principales solo con USB abierto y G-code cargado."""
        puerto_abierto = bool(self.serial_port and self.serial_port.is_open)
        lineas = getattr(self, "pc_gcode_lines", None) or []
        hay_gcode = any(str(linea).strip() for linea in lineas)
        bloqueado = bool(getattr(self, "pc_gcode_execution_blocked", False))
        habilitados = puerto_abierto and hay_gcode and not bloqueado
        for nombre in ("boton_start_nuevo",):
            boton = getattr(self, nombre, None)
            if boton is not None:
                boton.setEnabled(habilitados)

    def _mensaje_seguimiento(self, texto):
        """Actualiza el panel de seguimiento si existe; si no, informa en la barra principal."""
        etiqueta = getattr(self, "track_hint", None)
        if etiqueta is not None:
            etiqueta.setText(texto)
        elif hasattr(self, "aviso"):
            self.aviso.setText(texto)

    def _preparar_seguimiento_para_ejecucion(self):
        """Crea la vista de seguimiento al iniciar desde los botones principales."""
        if getattr(self, "tracking_widget", None) is None:
            contenido = "\n".join(getattr(self, "pc_gcode_lines", []) or [])
            if contenido.strip():
                self.mostrar_seguimiento_en_area(contenido)

    def actualizar_habilitacion(self):
        # El objeto serial_port abstrae tanto USB como el transporte WebSocket WiFi.
        # El botón de desbloqueo debe estar disponible en cualquiera de los dos.
        conectado = bool(self.serial_port and self.serial_port.is_open)
        en_alarma = (
            self.machine_state.lower().startswith(("alarm", "error"))
            or self.emergency_input_active
        )
        self.boton_quitar_alarma.setStyleSheet(
            self.estilo_boton_quitar_alarma(en_alarma)
        )
        self.boton_quitar_alarma.setEnabled(conectado)
        # MUESTREAR PCB solo se habilita si hay COM abierto y un G-code cargado.
        gcode_cargado = bool(self.pc_gcode_lines and any(line.strip() for line in self.pc_gcode_lines))
        self.boton_palpado.setEnabled(conectado and gcode_cargado and not self.probe_active)
        # La activación del fichero compensado es el indicador de readiness
        # persistente en la ventana principal. Las flags del diálogo de palpado
        # no necesariamente pertenecen a este objeto y pueden dejar los botones
        # bloqueados tras un muestreo válido.
        muestreo_compensado_ok = bool(
            getattr(self, "pc_gcode_compensated", False)
            and not self.pc_gcode_execution_blocked
        )
        if hasattr(self, "boton_start_nuevo"):
            self.boton_start_nuevo.setEnabled(
                conectado and gcode_cargado and muestreo_compensado_ok
            )
        if hasattr(self, "boton_blk_nuevo"):
            self.boton_blk_nuevo.setEnabled(
                conectado and gcode_cargado and muestreo_compensado_ok
            )
        en_reposo = (
            conectado
            and self.machine_state == "Idle"
            and not self.emergency_input_active
        )
        ocupado = (
            self.jog_active or self.reading_settings or self.saving_settings
        )

        habilitado_jog = en_reposo and not ocupado
        for boton in self.jog_buttons:
            boton.setEnabled(habilitado_jog)
        for boton in self.continuous_buttons:
            # El botón que inició el movimiento permanece habilitado para que
            # Qt reciba siempre el evento released cuando el usuario lo suelte.
            boton.setEnabled(
                habilitado_jog
                or (self.continuous_active and boton is self.continuous_pressed_button)
            )

        # Cero de display: cambia el origen de trabajo sin mover ningún eje.
        puede_poner_cero = en_reposo and not ocupado
        for boton in self.boton_cero.values():
            boton.setEnabled(puede_poner_cero)

        self.boton_leer.setEnabled(
            conectado and not self.reading_settings and not self.saving_settings
        )

        # Una vez leídos los seis parámetros, los campos quedan editables.
        puede_editar = conectado and self.settings_loaded and not ocupado
        puede_guardar = puede_editar and en_reposo
        for campo in self.campos.values():
            campo.setEnabled(puede_editar)
        self.boton_guardar.setEnabled(puede_guardar)

        self._actualizar_botones_programa()

        # V3.37: diagnóstico de habilitación del panel, solo registra cuando
        # cambia la combinación de estados (evita inundar la consola).
        try:
            snapshot = (
                conectado, self.machine_state, self.emergency_input_active,
                self.jog_active, self.continuous_active, self.reading_settings,
                self.saving_settings, habilitado_jog, puede_poner_cero,
                self.boton_quitar_alarma.isEnabled(), self.boton_leer.isEnabled(),
            )
            if snapshot != getattr(self, "_wifi_panel_diag_snapshot", None):
                self._wifi_panel_diag_snapshot = snapshot
                if hasattr(self, "consola_respuestas"):
                    marca = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
                    self.consola_respuestas.appendPlainText(
                        f"{marca}  PANEL  conectado={conectado} estado={self.machine_state} "
                        f"E={self.emergency_input_active} jog={self.jog_active} "
                        f"cont={self.continuous_active} read={self.reading_settings} "
                        f"save={self.saving_settings} jog_btn={habilitado_jog} "
                        f"zero_btn={puede_poner_cero} alarm_btn={self.boton_quitar_alarma.isEnabled()} "
                        f"read_btn={self.boton_leer.isEnabled()}"
                    )
        except Exception:
            pass


    def actualizar_senal_wifi(self):
        """Consulta RSSI solo cuando no está activo el socket principal de control.
        Durante el diagnóstico WiFi evitamos abrir un segundo WebSocket a FluidNC,
        para descartar interferencia entre conexiones concurrentes al mismo servidor.
        """
        puerto = getattr(self, "serial_port", None)
        if getattr(self, "connection_mode", "USB") == "WIFI" and puerto and getattr(puerto, "is_open", False):
            if not getattr(self, "_wifi_rssi_suppressed_logged", False):
                self._wifi_rssi_suppressed_logged = True
                self.diagnostico_wifi("RSSI independiente pausado: socket control WiFi activo (evitando segundo WebSocket concurrente)")
            return
        self._wifi_rssi_suppressed_logged = False
        if getattr(self, "_wifi_rssi_worker", None) is not None and self._wifi_rssi_worker.isRunning():
            return
        ip = self.edit_ip.text().strip()
        if not ip:
            return
        self._wifi_rssi_worker = TrabajadorRSSIFluidNC(ip)
        self._wifi_rssi_worker.resultado.connect(self.indicador_senal_wifi.set_signal)
        self._wifi_rssi_worker.start()

    def actualizar_indicador_pin(self, pin, activo=None):
        """Muestra una entrada activa, libre o todavía sin datos."""
        punto, texto, caja, nombre = self.indicadores_pines[pin]
        if activo is None:
            estado = "SIN DATOS"
            fondo, borde, color = "#252b33", "#566171", "#aab3bf"
            color_punto = "#8994a3"
        elif activo:
            estado = "ACTIVO"
            fondo, borde, color = "#351e23", "#a84750", "#ff8585"
            color_punto = "#ff555f"
        else:
            estado = "LIBRE"
            fondo, borde, color = "#101b20", "#258052", "#80e0ad"
            color_punto = "#35d68b"

        # PROBE usa la letra P del campo Pn: de FluidNC (GPIO35 en TinyBee).
        # Rojo = entrada activa; verde = entrada libre.
        if pin == "P":
            texto.setText(f"{nombre} - {estado}")
        else:
            texto.setText(f"{nombre} - {estado}")
        texto.setStyleSheet(
            f"color: {color}; font-weight: bold; font-size: 11px;"
        )
        punto.setStyleSheet(f"color: {color_punto}; font-size: 17px;")
        caja.setStyleSheet(
            "QFrame#indicadorPin { "
            f"background-color: {fondo}; border: 1px solid {borde}; "
            "border-radius: 9px; }"
        )

    def resetear_indicadores_pines(self):
        for pin in ("P", "X", "Y", "Z"):
            self.actualizar_indicador_pin(pin, None)

    def actualizar_pines_desde_estado(self, linea):
        """Interpreta Pn: del informe '?' estándar de FluidNC.

        FluidNC incluye en Pn las entradas que están activas en ese instante.
        Si el campo no aparece, no hay entradas de esas clases activas.
        """
        partes = linea.strip().strip("<>").split("|")
        campo_pn = next((parte[3:] for parte in partes if parte.startswith("Pn:")), None)
        activos = set()
        if campo_pn:
            activos = {letra for letra in campo_pn.upper() if letra in "PXYZE"}

        self.pines_estado_conocido = True
        self.probe_pin_active = "P" in activos
        self.emergency_input_active = "E" in activos
        for pin in ("P", "X", "Y", "Z"):
            self.actualizar_indicador_pin(pin, pin in activos)

    def iniciar_jog_continuo(self, direccion, boton):
        self.diagnostico_wifi(f"FUNCION iniciar_jog_continuo({direccion})")
        self.actualizar_indicador_cero_verificado(False)
        """Inicia un jog largo; soltar la tecla/boton lo cancela inmediatamente."""
        if not self.serial_port or not self.serial_port.is_open:
            self.diagnostico_wifi("CONTINUO BLOQUEO: enlace no abierto")
            return
        if self.machine_state != "Idle" or self.jog_active:
            self.diagnostico_wifi(f"CONTINUO BLOQUEO: estado={self.machine_state} jog_active={self.jog_active}")
            return
        if self.reading_settings or self.saving_settings:
            self.diagnostico_wifi("CONTINUO BLOQUEO: leyendo/guardando ajustes")
            return

        self.jog_active = True
        self.continuous_active = True
        self.continuous_direction = direccion
        self.continuous_pressed_button = boton
        self.continuous_waiting_move = True
        self.continuous_seen_jog = False
        self.continuous_distance_sent = 400.0
        self.actualizar_habilitacion()

        eje = direccion[0]
        signo = 1 if direccion[1] == "+" else -1
        velocidad = self.velocidad.value()
        # Un único tramo largo evita que el movimiento se detenga cada 20 mm.
        # El byte realtime 0x85 enviado al soltar cancela el movimiento en curso.
        comando = f"$J=G91 G21 {eje}{400.0 * signo:.3f} F{velocidad}\n"
        self.diagnostico_wifi(f"CONTINUO comando generado {comando.strip()!r}")
        try:
            self.escribir_serie(comando.encode("ascii"))
            self.aviso.setText(
                f"Movimiento continuo {eje}{400.0 * signo:+.0f} mm · "
                f"{velocidad} mm/min · suelta la tecla para detener"
            )
        except Exception as error:
            self.detener_jog_continuo(f"Error de movimiento continuo: {error}")

    def enviar_siguiente_tramo_continuo(self):
        # Se conserva como punto de entrada por compatibilidad; el jog ahora
        # se envía en una sola orden larga y no se divide en tramos de 20 mm.
        return

    def parar_jog_continuo(self):
        self.detener_jog_continuo("Movimiento continuo detenido")

    def detener_jog_continuo(self, mensaje="Movimiento continuo detenido"):
        """Cancela el jog y limpia el estado incluso al perder foco o conexión."""
        estaba_activo = self.continuous_active or self.jog_active
        self.continuous_active = False
        self.continuous_direction = None
        self.continuous_waiting_move = False
        self.continuous_seen_jog = False
        self.continuous_pressed_button = None
        if estaba_activo and self.serial_port and self.serial_port.is_open:
            try:
                self.escribir_serie(b"\x85")
            except Exception as error:
                mensaje = f"Error al cancelar movimiento continuo: {error}"
        self.jog_active = False
        self.aviso.setText(mensaje)
        self.actualizar_habilitacion()

    def actualizar_coordenadas_forzadas(self):
        """Fuerza una consulta realtime; el antiguo panel visual ya no se muestra."""
        if not hasattr(self, "coord_main_status"):
            return
        if not self.serial_port or not self.serial_port.is_open:
            self.coord_main_status.setText("No hay conexión USB con FluidNC.")
            return
        try:
            self.escribir_serie(b"?")
            self.coord_main_status.setText("Consulta enviada. Esperando respuesta de FluidNC...")
            QTimer.singleShot(250, self.actualizar_vista_coordenadas)
            QTimer.singleShot(700, self.actualizar_vista_coordenadas)
        except Exception as error:
            self.coord_main_status.setText(f"Error consultando coordenadas: {error}")

    def fijar_referencia_maquina(self):
        """Guarda MPos actual como cero visual relativo, sin falsear el cero de FluidNC."""
        if not self.serial_port or not self.serial_port.is_open:
            self.coord_main_status.setText("Conecta primero con FluidNC.")
            return
        if self.machine_state != "Idle" or self.jog_active or self.continuous_active or self.probe_active:
            self.coord_main_status.setText("Para fijar la referencia, la máquina debe estar en Idle y sin movimientos.")
            return
        if not self.ultima_mpos:
            self.actualizar_coordenadas_forzadas()
            self.coord_main_status.setText("Todavía no hay MPos válida. Actualiza y vuelve a pulsar.")
            return
        self.referencia_mpos = list(self.ultima_mpos)
        self.actualizar_vista_coordenadas()
        self.coord_main_status.setText("Referencia visual de máquina guardada. No cambia el cero físico ni los offsets de FluidNC.")

    def actualizar_vista_coordenadas(self):
        """Actualiza las antiguas lecturas si el panel está presente."""
        if not hasattr(self, "coord_main_labels") or not hasattr(self, "coord_main_status"):
            return
        for sistema, atributo in (("WPos", "ultima_wpos"), ("MPos", "ultima_mpos")):
            valores = getattr(self, atributo, None)
            if valores and len(valores) == 3:
                if sistema == "MPos" and self.referencia_mpos is not None:
                    valores = [v-r for v, r in zip(valores, self.referencia_mpos)]
                    prefijo = "ΔM"
                else:
                    prefijo = sistema[0]
                self.coord_main_labels[sistema].setText(
                    f"{prefijo} X {valores[0]:+.3f}  Y {valores[1]:+.3f}  Z {valores[2]:+.3f}"
                )
            else:
                self.coord_main_labels[sistema].setText("X —   Y —   Z —")
        if self.ultima_coordenada_status_time is not None:
            edad = max(0.0, time.monotonic() - self.ultima_coordenada_status_time)
            wco = self.last_wco
            wco_txt = ("WCO " + ", ".join(f"{v:+.3f}" for v in wco)) if wco is not None else "WCO todavía no recibido"
            origen_wpos = "WPos directa" if self.last_status_line and "WPos:" in self.last_status_line else "WPos calculada (MPos − WCO)"
            self.coord_main_status.setText(f"Última lectura: {edad:.1f} s · {origen_wpos} · {wco_txt}")

    def aplicar_coordenada_z_manual(self):
        """Asigna un valor a WPos Z en FluidNC sin realizar movimiento físico."""
        if not self.serial_port or not self.serial_port.is_open:
            self.coord_main_status.setText("Conecta primero con FluidNC.")
            return
        if self.machine_state != "Idle" or self.jog_active or self.continuous_active or self.probe_active:
            self.coord_main_status.setText("Para ajustar Z, FluidNC debe estar en Idle y sin movimientos ni palpado.")
            return
        if self.reading_settings or self.saving_settings:
            self.coord_main_status.setText("Espera a que termine la operación actual.")
            return
        try:
            valor = float(self.spin_z_trabajo.value())
            comando = f"G10 L20 P0 Z{valor:.3f}\n"
            self.escribir_serie(comando.encode("ascii"))
            self.serial_port.flush()
            self.coord_main_status.setText(f"Asignando Z de trabajo = {valor:+.3f} mm. El eje no se mueve.")
            QTimer.singleShot(400, self.solicitar_estado)
            QTimer.singleShot(1000, self.solicitar_estado)
        except Exception as error:
            self.coord_main_status.setText(f"Error ajustando Z de trabajo: {error}")

    def aplicar_resultado_retirada_a_z(self):
        """Asigna a WPos Z la diferencia MPos Z calculada en el último muestreo."""
        if not self.serial_port or not self.serial_port.is_open:
            self.aviso.setText("Conecta primero por USB")
            return
        if self.machine_state != "Idle" or self.jog_active or self.continuous_active or self.probe_active:
            self.aviso.setText("Para aplicar el resultado, FluidNC debe estar en Idle y sin movimientos")
            return
        if self.reading_settings or self.saving_settings:
            self.aviso.setText("Espera a que termine la operación actual")
            return
        with self.probe_state_lock:
            delta = self.probe_state_data.get("mpos_z_delta")
            first_z = self.probe_state_data.get("first_contact_mpos_z")
            final_z = self.probe_state_data.get("final_mpos_z")
        if delta is None or first_z is None or final_z is None:
            self.aviso.setText("Primero realiza un muestreo completo para obtener el resultado de retirada Z")
            return
        try:
            valor = abs(float(delta))
            if not (0.0 < valor < 1000.0):
                raise ValueError("El resultado calculado está fuera del rango permitido")
            comando = f"G10 L20 P0 Z{valor:.4f}\n"
            self.escribir_serie(comando.encode("ascii"))
            self.serial_port.flush()
            self.aviso.setText(
                f"Aplicando resultado de retirada Z ({valor:+.3f} mm) como Z de trabajo. El eje no se mueve."
            )
            QTimer.singleShot(400, self.solicitar_estado)
            QTimer.singleShot(1000, self.solicitar_estado)
        except Exception as error:
            self.aviso.setText(f"Error aplicando el resultado a Z: {error}")

    def actualizar_indicador_cero_verificado(self, verificado):
        """Colorea los DRO de X/Y/Z solo mientras el cero esté confirmado."""
        self.zero_verified = bool(verificado)
        color = "#ffd400" if self.zero_verified else TEXTO
        for etiqueta in getattr(self, "posiciones", {}).values():
            etiqueta.setStyleSheet(
                f"color:{color};font-size:17px;font-weight:bold;"
            )

    def poner_cero_todo(self):
        """Fija simultáneamente X, Y y Z a cero en el sistema de trabajo activo."""
        if not self.serial_port or not self.serial_port.is_open:
            self.aviso.setText("Conecta primero por USB")
            return
        if self.machine_state != "Idle" or self.jog_active or self.continuous_active:
            self.aviso.setText("Para poner a cero, FluidNC debe estar en Idle")
            return
        if self.reading_settings or self.saving_settings:
            self.aviso.setText("Espera a que termine la operación actual")
            return
        try:
            self.actualizar_indicador_cero_verificado(False)
            self.zero_pending_axis = "XYZ"
            self.zero_verify_started_at = time.monotonic()
            self.zero_wait_message_shown = False
            self.escribir_serie(b"G10 L20 P0 X0 Y0 Z0\n")
            self.serial_port.flush()
            self.aviso.setText("Enviando ZERO ALL...")
            # La consulta continua se activa al recibir el OK de FluidNC.
        except Exception as error:
            self.zero_pending_axis = None
            self.aviso.setText(f"Error ejecutando ZERO ALL: {error}")

    def goto_cero_seguro(self):
        """Retorno: despeja Z a +5 mm, retorna X/Y a cero y luego baja Z a cero."""
        if not self.serial_port or not self.serial_port.is_open:
            self.aviso.setText("Conecta primero por USB")
            return
        if self.machine_state != "Idle" or self.jog_active or self.continuous_active:
            self.aviso.setText("GOTO CERO requiere FluidNC en Idle")
            return
        if self.reading_settings or self.saving_settings:
            self.aviso.setText("Espera a que termine la operación actual")
            return
        try:
            z_actual = float(self.posiciones["Z"].text().replace(",", "."))
            velocidad = int(self.velocidad.value())
            if not (0 < velocidad <= 100000):
                raise ValueError("Velocidad de movimiento no válida")
            # Secuencia: despejar Z, retornar XY y finalmente bajar Z a cero.
            comandos = ["G90 G21"]
            if z_actual < 5.0:
                comandos.append(f"G1 Z5 F{velocidad}")
            comandos.append(f"G1 X0 Y0 F{velocidad}")
            comandos.append(f"G1 Z0 F{velocidad}")
            comando = "\n".join(comandos) + "\n"
            self.escribir_serie(comando.encode("ascii"))
            self.serial_port.flush()
            self.aviso.setText("GOTO CERO enviado: Z despejada, retorno X/Y a cero y descenso final a Z0")
            QTimer.singleShot(500, self.solicitar_estado)
            QTimer.singleShot(1500, self.solicitar_estado)
        except (ValueError, KeyError) as error:
            self.aviso.setText(f"GOTO CERO cancelado: no hay posición Z válida ({error})")
        except Exception as error:
            self.aviso.setText(f"Error ejecutando GOTO CERO: {error}")

    def poner_cero_display(self, eje):
        self.actualizar_indicador_cero_verificado(False)
        """Fija en cero la coordenada de trabajo del eje, sin movimiento físico."""
        if eje not in ("X", "Y", "Z"):
            return
        if not self.serial_port or not self.serial_port.is_open:
            self.aviso.setText("Conecta primero por USB")
            return
        if self.machine_state != "Idle" or self.jog_active or self.continuous_active:
            self.aviso.setText("Para poner a cero, FluidNC debe estar en Idle")
            return
        if self.reading_settings or self.saving_settings:
            self.aviso.setText("Espera a que termine la operación actual")
            return
        try:
            # Mismo comando que funcionaba en la HMI web de FluidNC:
            # fija a cero el eje seleccionado en el sistema de trabajo activo,
            # sin desplazar físicamente ningún motor.
            comando = f"G10 L20 P0 {eje}0\n"
            self.zero_pending_axis = eje
            self.escribir_serie(comando.encode("ascii"))
            self.serial_port.flush()
            self.aviso.setText(f"Enviando cero de trabajo {eje}...")
            # Igual que en la HMI web V175: refrescar la posición tras
            # 400 ms y nuevamente tras 1000 ms, sin bloquear la interfaz.
            QTimer.singleShot(400, self.solicitar_estado)
            QTimer.singleShot(1000, self.solicitar_estado)
        except Exception as error:
            self.aviso.setText(f"Error poniendo {eje} a cero: {error}")

    def poner_cero_eje(self, eje):
        """Posiciona solamente el eje seleccionado en cero de trabajo G54."""
        if eje not in ("X", "Y", "Z"):
            return
        if not self.serial_port or not self.serial_port.is_open:
            self.aviso.setText("Conecta primero por USB")
            return
        if self.machine_state != "Idle" or self.jog_active or self.continuous_active:
            self.aviso.setText("Para regresar a cero, FluidNC debe estar en Idle")
            return
        if self.reading_settings or self.saving_settings:
            self.aviso.setText("Espera a que termine la operación actual")
            return

        # La lectura de coordenadas es de trabajo (WPos o MPos-WCO).
        # Si ya está en cero, evitamos enviar una orden de movimiento.
        try:
            posicion = float(self.posiciones[eje].text().replace(",", "."))
        except (ValueError, KeyError):
            self.aviso.setText("Todavía no hay una posición válida del eje")
            return
        if abs(posicion) <= 0.005:
            self.aviso.setText(f"El eje {eje} ya está en cero")
            return

        velocidad = self.velocidad.value()
        # Jog absoluto: se desplaza únicamente el eje indicado hasta la
        # coordenada de trabajo 0 del sistema actualmente activo (G54).
        comando = f"G90 G21 G1 {eje}0 F{velocidad}\n"
        try:
            self.escribir_serie(comando.encode("ascii"))
            self.jog_active = True
            self.return_zero_active = True
            self.return_zero_seen_jog = False
            self.return_zero_axis = eje
            self.aviso.setText(
                f"Regresando eje {eje} a cero · {velocidad} mm/min"
            )
            self.actualizar_habilitacion()
        except Exception as error:
            self.jog_active = False
            self.return_zero_active = False
            self.return_zero_seen_jog = False
            self.return_zero_axis = None
            self.aviso.setText(f"Error regresando {eje} a cero: {error}")

    def iniciar_jog(self, direccion):
        self.diagnostico_wifi(f"FUNCION iniciar_jog({direccion})")
        self.actualizar_indicador_cero_verificado(False)
        if not self.serial_port or not self.serial_port.is_open:
            self.diagnostico_wifi("BLOQUEO: puerto/socket no abierto")
            return
        if self.machine_state != "Idle" or self.jog_active:
            self.diagnostico_wifi(f"BLOQUEO: machine_state={self.machine_state} jog_active={self.jog_active}")
            return
        eje = direccion[0]
        signo = 1 if direccion[1] == "+" else -1
        distancia = (self.distancia.value() / 10.0) * signo
        velocidad = self.velocidad.value()
        comando = f"$J=G91 {eje}{distancia:.3f} F{velocidad}\n"
        self.diagnostico_wifi(f"JOG comando generado {comando.strip()!r}")
        try:
            self.escribir_serie(comando.encode("ascii"))
            self.jog_active = True
            self.aviso.setText(
                f"Jog solicitado: {eje}{distancia:+.1f} mm · {velocidad} mm/min"
            )
            self.actualizar_habilitacion()
        except Exception as error:
            self.diagnostico_wifi(f"JOG ERROR {type(error).__name__}: {error}")
            self.aviso.setText(f"Error de movimiento: {error}")

    def cancelar_jog(self):
        if not self.jog_active:
            return
        if self.serial_port and self.serial_port.is_open:
            try:
                self.escribir_serie(b"\x85")
            except Exception as error:
                self.aviso.setText(f"Error cancelando jog: {error}")
        self.jog_active = False
        self.actualizar_habilitacion()

    def leer_ajustes(self):
        """Lee los seis parámetros necesarios sin mezclar respuestas del sondeo '?'."""
        if not self.serial_port or not self.serial_port.is_open:
            self.aviso.setText("Conecta primero por USB")
            return
        if self.machine_state != "Idle":
            self.aviso.setText("Para leer los parámetros, FluidNC debe estar en Idle")
            return
        if self.saving_settings or self.reading_settings:
            return

        # El sondeo periódico también puede devolver 'ok'. Lo pausamos para que
        # ese 'ok' no se confunda con el final de la respuesta al comando '$$'.
        self.timer_estado.stop()
        self.timer_lectura.stop()
        self.reading_settings = True
        self.settings_loaded = False
        self.read_seen.clear()
        self.buffer_serie = ""
        try:
            self.serial_port.reset_input_buffer()
            self.actualizar_habilitacion()
            self.aviso.setText("Leyendo parámetros de FluidNC...")
            self.escribir_serie(b"$$\n")
            self.timer_lectura.start(8000)
        except Exception as error:
            self.reading_settings = False
            self.timer_estado.start(100)
            self.aviso.setText(f"Error leyendo parámetros: {error}")
            self.actualizar_habilitacion()

    def procesar_ajuste(self, linea):
        if linea == "ok":
            requeridos = {100, 101, 102, 110, 111, 112}
            # Solo damos por terminada la lectura cuando han llegado los seis
            # parámetros. Así ignoramos un 'ok' residual de una consulta anterior.
            if requeridos.issubset(self.read_seen):
                self.timer_lectura.stop()
                self.reading_settings = False
                self.settings_loaded = True
                self.timer_estado.start(100)
                self.aviso.setText("Parámetros leídos. Ya puedes modificarlos y guardar.")
                self.actualizar_habilitacion()
            return

        match = re.match(r"^\$(\d+)=([-+]?\d+(?:\.\d+)?)$", linea)
        if not match:
            return
        numero = int(match.group(1))
        valor = float(match.group(2))
        mapa = {
            100: "Pasos X", 101: "Pasos Y", 102: "Pasos Z",
            110: "Velocidad X", 111: "Velocidad Y", 112: "Velocidad Z",
        }
        nombre = mapa.get(numero)
        if nombre:
            valor_pantalla = valor / 60.0 if numero in (110, 111, 112) else valor
            self.campos[nombre].setValue(valor_pantalla)
            self.read_seen.add(numero)

    def lectura_timeout(self):
        if not self.reading_settings:
            return
        self.reading_settings = False
        self.settings_loaded = False
        self.timer_estado.start(100)
        faltan = sorted({100, 101, 102, 110, 111, 112} - self.read_seen)
        self.aviso.setText(
            "No se recibieron todos los parámetros. Faltan: "
            + ", ".join(f"${n}" for n in faltan)
            + ". Pulsa LEER para intentarlo de nuevo."
        )
        self.actualizar_habilitacion()

    def guardar_ajustes(self):
        """Envía los seis parámetros a FluidNC, uno a uno y esperando cada OK."""
        if not self.serial_port or not self.serial_port.is_open:
            self.aviso.setText("Conecta primero por USB")
            return
        if self.machine_state != "Idle":
            self.aviso.setText("Para guardar, FluidNC debe estar en Idle")
            return
        if not self.settings_loaded:
            self.aviso.setText("Pulsa LEER antes de modificar o guardar")
            return
        if self.saving_settings or self.reading_settings:
            return

        # Las velocidades se convierten de mm/s a mm/min antes de enviarlas.
        parametros = [
            ("Pasos X", 100, 1.0),
            ("Pasos Y", 101, 1.0),
            ("Pasos Z", 102, 1.0),
            ("Velocidad X", 110, 60.0),
            ("Velocidad Y", 111, 60.0),
            ("Velocidad Z", 112, 60.0),
        ]
        cola = []
        for nombre, numero, factor in parametros:
            valor = self.campos[nombre].value() * factor
            if valor <= 0:
                self.aviso.setText(f"El valor de {nombre} debe ser mayor que cero")
                return
            cola.append((f"${numero}={valor:.3f}", nombre))

        self.save_queue = cola
        self.save_waiting_ack = False
        self.save_current_name = ""
        self.saving_settings = True
        self.timer_estado.stop()
        self.timer_guardar.stop()
        self.buffer_serie = ""
        try:
            self.serial_port.reset_input_buffer()
        except Exception:
            pass
        self.aviso.setText("Guardando parámetros en FluidNC...")
        self.actualizar_habilitacion()
        QTimer.singleShot(200, self.enviar_siguiente_ajuste)

    def enviar_siguiente_ajuste(self):
        if not self.saving_settings:
            return
        if not self.serial_port or not self.serial_port.is_open:
            self.finalizar_guardado(False, "Se perdió la conexión USB")
            return

        if not self.save_queue:
            self.finalizar_guardado(True, "Parámetros guardados correctamente en FluidNC")
            return

        comando, nombre = self.save_queue.pop(0)
        try:
            self.escribir_serie((comando + "\n").encode("ascii"))
            self.save_current_name = nombre
            self.save_waiting_ack = True
            self.aviso.setText(f"Guardando {nombre}...")
            self.timer_guardar.start(2500)
        except Exception as error:
            self.finalizar_guardado(False, f"Error enviando {nombre}: {error}")

    def procesar_respuesta_guardado(self, linea):
        texto = linea.strip()
        if texto == "ok":
            # Ignora respuestas antiguas del sondeo recibidas antes del primer comando.
            if not self.save_waiting_ack:
                return
            self.timer_guardar.stop()
            self.save_waiting_ack = False
            QTimer.singleShot(80, self.enviar_siguiente_ajuste)
        elif texto.lower().startswith(("error", "alarm")):
            self.timer_guardar.stop()
            self.finalizar_guardado(False, f"FluidNC rechazó {self.save_current_name}: {texto}")

    def guardar_timeout(self):
        if self.saving_settings and self.save_waiting_ack:
            self.finalizar_guardado(
                False,
                f"FluidNC no confirmó {self.save_current_name}. Pulsa LEER para comprobar los valores."
            )

    def finalizar_guardado(self, correcto, mensaje):
        self.timer_guardar.stop()
        self.timer_lectura.stop()
        self.saving_settings = False
        self.save_waiting_ack = False
        self.save_queue = []
        self.save_current_name = ""
        if correcto:
            self.settings_loaded = True
        else:
            # Puede haber quedado algún parámetro aplicado; volver a leer antes de editar.
            self.settings_loaded = False
        if self.serial_port and self.serial_port.is_open:
            self.timer_estado.start(100)
        self.aviso.setText(mensaje)
        self.actualizar_habilitacion()

    def seleccionar_carpeta_gcode(self):
        """Permite elegir y recordar la carpeta habitual de programas G-code."""
        carpeta = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta habitual de G-code",
            self.gcode_folder or str(pathlib.Path.home())
        )
        if not carpeta:
            return
        self.gcode_folder = str(pathlib.Path(carpeta))
        self.app_settings.setValue("gcode_folder", self.gcode_folder)
        if hasattr(self, "gcode_folder_label"):
            self.gcode_folder_label.setText(self.gcode_folder)
            self.gcode_folder_label.setToolTip(self.gcode_folder)
        self.aviso.setText(f"Carpeta G-code seleccionada: {self.gcode_folder}")

    @staticmethod
    def _extraer_primera_profundidad_negativa(lineas):
        """Extrae en positivo el primer valor Z negativo, ignorando comentarios."""
        patron = re.compile(r"(?:^|\s)Z\s*(-?(?:\d+(?:\.\d*)?|\.\d+))", re.IGNORECASE)
        for linea in lineas:
            limpia = re.sub(r"\([^)]*\)|;.*$", "", linea)
            coincidencia = patron.search(limpia)
            if coincidencia:
                try:
                    valor = float(coincidencia.group(1))
                except ValueError:
                    continue
                if valor < 0:
                    return abs(valor)
        return None

    def abrir_archivos_pc(self):
        """Abre el selector de G-code y carga el archivo con el flujo original."""
        carpeta = self.gcode_folder or str(pathlib.Path.home())
        archivo, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo G-code",
            carpeta,
            "Archivos G-code (*.tap *.tab *.nc *.iso *.gcode *.ngc *.cnc *.eia *.min *.mpf *.spf);;Todos los archivos (*.*)"
        )
        if archivo:
            self.cargar_gcode_desde_ruta(archivo)

    def _anadir_gcode_reciente(self, archivo):
        """Guarda hasta 10 rutas recientes, persistentes entre sesiones."""
        ruta = str(pathlib.Path(archivo))
        actuales = [p for p in self.gcode_recent_files if p != ruta and pathlib.Path(p).is_file()]
        self.gcode_recent_files = [ruta] + actuales
        self.gcode_recent_files = self.gcode_recent_files[:10]
        self.app_settings.setValue("gcode_recent_files", self.gcode_recent_files)

    def mostrar_archivos_recientes(self):
        """Despliega los últimos G-code utilizados y permite reabrir uno."""
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background:#17283c; color:#f1f6ff; border:1px solid #399ac4; padding:5px; }"
            "QMenu::item { padding:7px 18px; }"
            "QMenu::item:selected { background:#176eaa; }"
        )
        disponibles = [p for p in self.gcode_recent_files if pathlib.Path(p).is_file()]
        self.gcode_recent_files = disponibles[:10]
        self.app_settings.setValue("gcode_recent_files", self.gcode_recent_files)
        if not disponibles:
            vacio = menu.addAction("No hay archivos recientes")
            vacio.setEnabled(False)
        else:
            for archivo in disponibles:
                accion = menu.addAction(pathlib.Path(archivo).name)
                accion.setToolTip(archivo)
                accion.triggered.connect(lambda checked=False, ruta=archivo: self.cargar_gcode_desde_ruta(ruta))
        menu.exec(self.boton_desplegable_archivos_nuevo.mapToGlobal(
            self.boton_desplegable_archivos_nuevo.rect().bottomLeft()
        ))

    def abrir_editor_gcode(self):
        """Editor G-code en ventana independiente; aplicar solo al aceptar."""
        lineas = getattr(self, "pc_gcode_lines", None) or []
        if not lineas:
            QMessageBox.information(self, "Editor G-code", "Primero carga un archivo G-code.")
            return
        dialogo = QDialog(self)
        dialogo.setWindowTitle("EDITAR G-CODE")
        dialogo.resize(900, 700)
        dialogo.setMinimumSize(650, 450)
        layout = QVBoxLayout(dialogo)
        layout.setContentsMargins(12, 12, 12, 12)
        # QPlainTextEdit está optimizado para documentos de texto plano grandes.
        texto = QPlainTextEdit(dialogo)
        texto.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        texto.setFont(QFont("Consolas", 11))
        texto.setStyleSheet("QPlainTextEdit { background:#151b24; color:#e7edf5; border:1px solid #40566b; border-radius:5px; selection-background-color:#315f91; }")
        texto.setPlainText("\n".join(lineas))
        resaltador = ResaltadorGCode(texto.document())
        layout.addWidget(texto, 1)
        fila = QHBoxLayout()
        fila.addStretch(1)
        aceptar = QPushButton("ACEPTAR")
        cancelar = QPushButton("CANCELAR")
        aceptar.setMinimumWidth(130); cancelar.setMinimumWidth(130)
        aceptar.setMinimumHeight(42); cancelar.setMinimumHeight(42)
        aceptar.setStyleSheet("QPushButton {background:#087d48;color:white;font-weight:bold;border:1px solid #39e58b;border-radius:6px;padding:8px;} QPushButton:hover {border:2px solid white;}")
        cancelar.setStyleSheet("QPushButton {background:#a32635;color:white;font-weight:bold;border:1px solid #ff6675;border-radius:6px;padding:8px;} QPushButton:hover {border:2px solid white;}")
        fila.addWidget(aceptar); fila.addWidget(cancelar)
        layout.addLayout(fila)
        aceptar.clicked.connect(dialogo.accept)
        cancelar.clicked.connect(dialogo.reject)
        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return
        contenido = texto.toPlainText()
        nuevas_lineas = contenido.splitlines()
        self.pc_gcode_lines = list(nuevas_lineas)
        self.pc_gcode_source_lines = list(nuevas_lineas)
        self.pc_gcode_compensated = False
        self.pc_gcode_execution_blocked = False
        self.pc_gcode_cut_depth = self._extraer_primera_profundidad_negativa(nuevas_lineas)
        # Actualiza dibujo y estado de la interfaz con el texto editado; no transmite nada a FluidNC.
        self.mostrar_gcode_sd(contenido)
        self.actualizar_habilitacion()
        self._actualizar_botones_programa()
        self.aviso.setText("G-code editado en memoria. No se ha enviado ninguna orden a la máquina.")

    def cargar_gcode_desde_ruta(self, archivo):
        """Carga un G-code concreto desde disco y conserva el flujo original de análisis/vista."""
        try:
            ruta = pathlib.Path(archivo)
            contenido = ruta.read_text(encoding="utf-8-sig", errors="replace")
        except Exception as exc:
            QMessageBox.critical(self, "Error al leer el archivo", str(exc))
            return False
        self.pc_gcode_path = str(ruta)
        self.pc_gcode_lines = contenido.splitlines()
        self.pc_gcode_source_path = str(ruta)
        self.pc_gcode_source_lines = list(self.pc_gcode_lines)
        self.pc_gcode_compensated = False
        self.pc_gcode_execution_blocked = False
        self.pc_gcode_cut_depth = self._extraer_primera_profundidad_negativa(self.pc_gcode_lines)
        self.pc_program_origin_active = False
        self.sd_selected = ruta.name
        self.gcode_folder = str(ruta.parent)
        self.app_settings.setValue("gcode_folder", self.gcode_folder)
        self._anadir_gcode_reciente(str(ruta))
        if hasattr(self, "gcode_folder_label"):
            self.gcode_folder_label.setText(self.gcode_folder)
            self.gcode_folder_label.setToolTip(self.gcode_folder)
        self.mostrar_gcode_sd(contenido)
        self.actualizar_habilitacion()
        return True

    def recargar_gcode_actual(self):
        """Recarga desde disco el último G-code abierto, sin alterar el archivo."""
        archivo = getattr(self, "pc_gcode_path", None)
        if not archivo:
            QMessageBox.information(self, "Actualizar G-code", "Primero selecciona un archivo G-code.")
            return
        self.cargar_gcode_desde_ruta(archivo)

    def cerrar_gcode_actual(self):
        """Descarga el G-code de la sesión y limpia únicamente su vista previa."""
        self.pc_gcode_path = None
        self.pc_gcode_lines = []
        self.pc_gcode_source_path = None
        self.pc_gcode_source_lines = []
        self.pc_gcode_compensated = False
        self.pc_gcode_execution_blocked = False
        self.pc_gcode_cut_depth = None
        self.pc_program_origin_active = False
        self.sd_selected = None
        preview = getattr(self, "workspace_gcode_plot", None)
        if preview is not None:
            self.workspace_panel.layout_panel.removeWidget(preview)
            preview.deleteLater()
            self.workspace_gcode_plot = None
        if getattr(self, "workspace_placeholder", None) is not None:
            self.workspace_placeholder.show()
        self.tracking_content = ""
        self.tracking_filename = None
        self.actualizar_habilitacion()
        self.aviso.setText("G-code cerrado. No se ha enviado ninguna orden a la máquina.")

    def abrir_archivos_sd(self):
        if not self.serial_port or not self.serial_port.is_open:
            self.aviso.setText("Conecta primero con FluidNC por USB")
            return
        if self.machine_state not in ("Idle", "Alarm"):
            self.aviso.setText("La lectura de la microSD requiere estado IDLE o ALARM")
            return
        if self.sd_dialog is None:
            self.crear_ventana_sd()
        self.sd_dialog.show()
        self.sd_dialog.raise_()
        self.consultar_archivos_sd()

    def crear_ventana_sd(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("LEER G-CODE · MICROSD")
        dialog.resize(820, 470)
        dialog.setMinimumSize(650, 360)
        root = QVBoxLayout(dialog)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        head = QHBoxLayout()
        title = QLabel("▤ LEER G-CODE · MICROSD")
        title.setStyleSheet("color:#55d8f4;font-size:16px;font-weight:800;")
        close = QPushButton("CERRAR")
        close.clicked.connect(dialog.close)
        head.addWidget(title)
        head.addStretch()
        head.addWidget(close)
        root.addLayout(head)

        info = QLabel("Conecta con FluidNC para consultar la tarjeta microSD.")
        info.setStyleSheet("color:#a9bbcf;padding:4px 0;")
        root.addWidget(info)

        table = QTableWidget(0, 3)
        table.setHorizontalHeaderLabels(["#", "Archivo", "Tamaño"])
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        table.setStyleSheet("QTableWidget{background:#101c2a;color:#eaf3ff;gridline-color:#40536a;border:1px solid #60758d;} QHeaderView::section{background:#1a2b40;color:#ffffff;padding:7px;font-weight:bold;border:1px solid #40536a;} QTableWidget::item{padding:6px;} QTableWidget::item:selected{background:#23435a;}")
        table.itemSelectionChanged.connect(self.seleccionar_archivo_sd)
        table.itemDoubleClicked.connect(lambda _item: self.leer_archivo_sd())
        root.addWidget(table, 1)

        status = QLabel("Lectura pendiente.")
        status.setWordWrap(True)
        status.setStyleSheet("color:#a9bbcf;padding:3px 0;")
        root.addWidget(status)

        buttons = QHBoxLayout()
        read = QPushButton("LEER ARCHIVO")
        delete = QPushButton("▣ BORRAR")
        add = QPushButton("＋ AÑADIR ARCHIVOS")
        refresh = QPushButton("↻ ACTUALIZAR LISTA")
        for b in (read, delete, add, refresh):
            b.setMinimumHeight(40)
            buttons.addWidget(b)
        read.clicked.connect(self.leer_archivo_sd)
        delete.clicked.connect(self.borrar_archivo_sd)
        add.clicked.connect(self.aviso_subida_sd)
        refresh.clicked.connect(self.consultar_archivos_sd)
        root.addLayout(buttons)

        self.sd_dialog = dialog
        self.sd_table = table
        self.sd_status = status
        self.sd_read_button = read
        self.sd_delete_button = delete
        self.sd_add_button = add
        self.sd_refresh_button = refresh
        self.sd_read_button.setEnabled(False)
        self.sd_delete_button.setEnabled(False)
        self.sd_dialog.setStyleSheet("QDialog{background:#142235;color:#eaf3ff;} QPushButton{background:#20364e;color:#fff;border:1px solid #3b5875;border-radius:9px;padding:8px 12px;font-weight:bold;} QPushButton:hover{background:#2a4965;} QPushButton:disabled{color:#78899b;background:#1b2a3b;}")

    def seleccionar_archivo_sd(self):
        rows = self.sd_table.selectionModel().selectedRows() if self.sd_table else []
        self.sd_selected = self.sd_table.item(rows[0].row(), 1).data(Qt.ItemDataRole.UserRole) if rows else None
        habilitado = bool(self.sd_selected and self.sd_mode is None and self.machine_state in ("Idle", "Alarm"))
        self.sd_read_button.setEnabled(habilitado)
        self.sd_delete_button.setEnabled(habilitado)

    def consultar_archivos_sd(self):
        if not self.serial_port or not self.serial_port.is_open:
            self.sd_status.setText("Conecta primero con FluidNC por USB.")
            return
        if self.machine_state not in ("Idle", "Alarm"):
            self.sd_status.setText("La máquina debe estar en IDLE o ALARM.")
            return
        self.sd_mode = "list"
        self.sd_files = []
        self.sd_selected = None
        self.sd_table.setRowCount(0)
        self.sd_status.setText("Consultando microSD…")
        self.sd_read_button.setEnabled(False)
        self.sd_delete_button.setEnabled(False)
        try:
            self.escribir_serie(b"$SD/List\n")
            self.sd_timer.start(2200)
            self.aviso.setText("Consultando archivos de la microSD…")
        except Exception as e:
            self.sd_mode = None
            self.sd_status.setText(f"Error consultando la microSD: {e}")

    def procesar_respuesta_sd(self, linea):
        if self.sd_mode == "list":
            for match in re.finditer(r"\[FILE:([^|\]]+)\|SIZE:(\d+)\]", linea):
                path = match.group(1).strip()
                size = int(match.group(2))
                if path and not any(x[0] == path for x in self.sd_files):
                    self.sd_files.append((path, size))
            if linea.lower().startswith(("error:", "alarm:")):
                self.sd_timer.stop()
                self.sd_mode = None
                self.sd_status.setText(f"FluidNC ha devuelto: {linea}")
                return
            if linea.lower() == "ok":
                self.sd_timer.stop()
                self.finalizar_operacion_sd()
            return
        if self.sd_mode == "read":
            if linea.lower() == "ok":
                self.sd_timer.stop()
                self.sd_mode = None
                self.mostrar_gcode_sd("\n".join(self.sd_buffer))
            elif linea.lower().startswith(("error:", "alarm:")):
                self.sd_timer.stop()
                self.sd_mode = None
                self.sd_status.setText(f"Error leyendo archivo: {linea}")
            else:
                self.sd_buffer.append(linea)
            return
        if self.sd_mode == "delete":
            self.sd_timer.stop()
            self.sd_mode = None
            if linea.lower() == "ok":
                self.sd_status.setText("Archivo borrado. Actualizando lista…")
                QTimer.singleShot(400, self.consultar_archivos_sd)
            elif linea.lower().startswith(("error:", "alarm:")):
                self.sd_status.setText(f"FluidNC no pudo borrar el archivo: {linea}")

    def finalizar_operacion_sd(self):
        if self.sd_mode == "list":
            self.sd_mode = None
            self.sd_table.setRowCount(len(self.sd_files))
            for i, (path, size) in enumerate(self.sd_files):
                number = QTableWidgetItem(str(i + 1))
                name = QTableWidgetItem(path)
                name.setData(Qt.ItemDataRole.UserRole, path)
                bytes_text = f"{size} B" if size < 1024 else f"{size / 1024:.1f} KB" if size < 1024 * 1024 else f"{size / (1024*1024):.2f} MB"
                amount = QTableWidgetItem(bytes_text)
                number.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                amount.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.sd_table.setItem(i, 0, number)
                self.sd_table.setItem(i, 1, name)
                self.sd_table.setItem(i, 2, amount)
            self.sd_status.setText(f"{len(self.sd_files)} archivo(s) encontrado(s). Selecciona uno y pulsa LEER ARCHIVO." if self.sd_files else "FluidNC no ha devuelto archivos [FILE:…]. Comprueba que la microSD esté montada y que $SD/List esté disponible.")
            self.seleccionar_archivo_sd()
        elif self.sd_mode == "read":
            self.sd_mode = None
            self.sd_status.setText("Tiempo agotado: FluidNC no terminó de enviar el archivo.")
        elif self.sd_mode == "delete":
            self.sd_mode = None
            self.sd_status.setText("Tiempo agotado esperando confirmación del borrado.")

    def leer_archivo_sd(self):
        if not self.sd_selected or self.sd_mode is not None:
            return
        self.sd_mode = "read"
        self.sd_buffer = []
        self.sd_status.setText(f"Leyendo {self.sd_selected}…")
        try:
            self.escribir_serie(("$SD/Show=" + self.sd_selected + "\n").encode("ascii"))
            self.sd_timer.start(15000)
        except Exception as e:
            self.sd_mode = None
            self.sd_status.setText(f"No se pudo solicitar el archivo: {e}")

    def mostrar_gcode_sd(self, contenido):
        """Muestra únicamente el dibujo XY del G-code en el área de trabajo.

        Cargar/visualizar el archivo no envía órdenes a FluidNC ni inicia RUN.
        """
        panel = self.workspace_panel
        if self.workspace_gcode_editor is not None:
            panel.layout_panel.removeWidget(self.workspace_gcode_editor)
            self.workspace_gcode_editor.deleteLater()
            self.workspace_gcode_editor = None
            self.workspace_gcode_highlighter = None
        if self.workspace_gcode_plot is not None:
            panel.layout_panel.removeWidget(self.workspace_gcode_plot)
            self.workspace_gcode_plot.deleteLater()
            self.workspace_gcode_plot = None
            self.workspace_main_plot = None
        if self.workspace_placeholder is not None:
            self.workspace_placeholder.hide()

        vista = QFrame()
        vista.setObjectName("gcodePreviewPanel")
        vista.setStyleSheet(
            "QFrame#gcodePreviewPanel { background:#142235; "
            "border:1px solid #31536b; border-radius:9px; }"
        )
        layout = QVBoxLayout(vista)
        layout.setContentsMargins(9, 8, 9, 8)
        layout.setSpacing(7)
        nombre = self.pc_gcode_path or self.sd_selected or "G-code"
        compensado = bool(getattr(self, "pc_gcode_compensated", False))
        titulo = QLabel(("G-CODE COMPENSADO · " if compensado else "VISTA PREVIA XY · ") + pathlib.Path(str(nombre)).name)
        titulo.setStyleSheet("color:#36d982;font-size:14px;font-weight:800;" if compensado else "color:#55d8f4;font-size:14px;font-weight:800;")
        layout.addWidget(titulo)
        indicacion = QLabel("Trayectoria del programa · Arrastrar para desplazar · Rueda para zoom")
        indicacion.setStyleSheet("color:#9db2c8;font-size:10px;")
        layout.addWidget(indicacion)
        plot = VistaPreviaGCode()
        plot.compensated = bool(getattr(self, "pc_gcode_compensated", False))
        plot.cargar(contenido)
        layout.addWidget(plot, 1)
        # V3.89: insertar la vista previa ANTES del panel EJECUCIÓN.
        # Así los cinco botones permanecen siempre debajo del área de trabajo.
        panel_ejecucion = getattr(self, "panel_ejecucion_nuevo", None)
        if panel_ejecucion is not None:
            indice_ejecucion = panel.layout_panel.indexOf(panel_ejecucion)
            if indice_ejecucion >= 0:
                panel.layout_panel.insertWidget(indice_ejecucion, vista, 1)
            else:
                panel.layout_panel.addWidget(vista, 1)
        else:
            panel.layout_panel.addWidget(vista, 1)
        self.workspace_main_plot = plot  # Seguimiento en la vista principal
        self.workspace_gcode_plot = vista
        self.tracking_content = contenido
        self.tracking_filename = pathlib.Path(str(nombre)).name
        self.aviso.setText("Vista previa G-code cargada. La máquina no se ha movido.")
        if hasattr(self, "boton_start_nuevo"):
            self._actualizar_botones_programa()

    def limpiar_area_trabajo(self):
        """Deja el área de trabajo limpia al iniciar o abrir una nueva sesión USB."""
        self.sd_run_pending = False
        self.sd_run_acknowledged = False
        preview = getattr(self, "workspace_gcode_plot", None)
        panel_preview = getattr(self, "workspace_panel", None)
        if preview is not None and panel_preview is not None:
            panel_preview.layout_panel.removeWidget(preview)
            preview.deleteLater()
            self.workspace_gcode_plot = None
            self.workspace_main_plot = None
        dialog = getattr(self, "tracking_dialog", None)
        if dialog is not None:
            dialog.close()
            dialog.deleteLater()
        self.tracking_dialog = None
        self.tracking_widget = None
        self.tracking_filename = None
        self.tracking_content = ""
        for nombre in ("track_coords", "track_info", "track_hint", "track_run", "track_hold", "track_cancel", "track_plot"):
            if hasattr(self, nombre):
                delattr(self, nombre)
        placeholder = getattr(self, "workspace_placeholder", None)
        if placeholder is not None:
            placeholder.setText("ÁREA DE TRABAJO")
            placeholder.show()
        if hasattr(self, "boton_start_nuevo"):
            self.actualizar_habilitacion()

    def abrir_visor_gcode(self):
        """Abre el visor previo; no envía órdenes ni inicia el mecanizado."""
        if getattr(self, "pc_gcode_execution_blocked", False):
            self.aviso.setText("RUN bloqueado: falta generar y activar correctamente el G-code compensado.")
            return
        lineas = getattr(self, "pc_gcode_lines", None) or []
        contenido = "\n".join(lineas)
        if not contenido.strip():
            self.aviso.setText("Primero carga un fichero G-code.")
            return
        if not self.serial_port or not self.serial_port.is_open:
            self.aviso.setText("Conecta primero con FluidNC por USB.")
            return

        nombre = pathlib.Path(getattr(self, "pc_gcode_path", "") or getattr(self, "sd_selected", "programa.gcode")).name
        dialog = QDialog(self)
        dialog.setWindowTitle("VISOR G-CODE · " + nombre)
        dialog.resize(1180, 720)
        dialog.setMinimumSize(760, 500)
        root = QVBoxLayout(dialog)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(9)

        encabezado = QHBoxLayout()
        titulo = QLabel("VISOR G-CODE · " + nombre)
        titulo.setStyleSheet("color:#55d8f4;font-size:15px;font-weight:800;")
        encabezado.addWidget(titulo)
        encabezado.addStretch()
        root.addLayout(encabezado)

        info = QLabel(f"Archivo: {nombre} · {len(lineas)} líneas recibidas.")
        info.setStyleSheet("color:#a9bbcf;background:#202a36;padding:6px;")
        root.addWidget(info)

        columnas = QHBoxLayout()
        codigo_panel = QFrame()
        codigo_panel.setStyleSheet("QFrame{background:#07121d;border:1px solid #31536b;border-radius:8px;}")
        codigo_layout = QVBoxLayout(codigo_panel)
        codigo_layout.setContentsMargins(8, 8, 8, 8)
        codigo_titulo = QLabel("CÓDIGO G-CODE")
        codigo_titulo.setStyleSheet("color:#9bd7f2;font-weight:bold;border:1px solid #31536b;padding:3px;")
        codigo_layout.addWidget(codigo_titulo)
        editor = QPlainTextEdit()
        editor.setReadOnly(True)
        editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        editor.setPlainText(contenido)
        editor.setStyleSheet("QPlainTextEdit{background:#07121d;color:#eaf3ff;border:0;font-family:Consolas,monospace;font-size:11px;}")
        editor.highlighter = ResaltadorGCode(editor.document())
        codigo_layout.addWidget(editor, 1)
        columnas.addWidget(codigo_panel, 1)

        dibujo_panel = QFrame()
        dibujo_panel.setStyleSheet("QFrame{background:#07121d;border:1px solid #31536b;border-radius:8px;}")
        dibujo_layout = QVBoxLayout(dibujo_panel)
        dibujo_layout.setContentsMargins(8, 8, 8, 8)
        dibujo_titulo = QLabel("VISTA PREVIA DEL DIBUJO · RUEDA DEL RATÓN: ZOOM")
        dibujo_titulo.setStyleSheet("color:#9bd7f2;font-weight:bold;border:1px solid #31536b;padding:3px;")
        dibujo_layout.addWidget(dibujo_titulo)
        dibujo = VistaPreviaGCode()
        dibujo.cargar(contenido)
        dibujo_layout.addWidget(dibujo, 1)
        columnas.addWidget(dibujo_panel, 1)
        root.addLayout(columnas, 1)

        pie = QHBoxLayout()
        estado = QLabel("Lectura completada. Revisa el programa antes de ejecutarlo.")
        estado.setStyleSheet("color:#a9bbcf;background:#202a36;padding:7px;")
        pie.addWidget(estado, 1)
        estilo_botones_pie = "background:#24445b;color:#fff;border:1px solid #3d7898;border-radius:9px;padding:9px 16px;font-weight:bold;"
        cerrar = QPushButton("CERRAR")
        continuar = QPushButton("RUN PROGRAMS")
        for boton in (cerrar, continuar):
            boton.setFixedSize(160, 42)
            boton.setStyleSheet(estilo_botones_pie)
        cerrar.clicked.connect(dialog.reject)
        pie.addWidget(continuar)
        pie.addWidget(cerrar)
        root.addLayout(pie)
        dialog.setStyleSheet("QDialog{background:#142235;color:#eaf3ff;} QPushButton{background:#20364e;color:#fff;border:1px solid #3b5875;border-radius:9px;padding:9px 16px;font-weight:bold;} QPushButton:hover{background:#2a4965;}")

        def abrir_seguimiento():
            dialog.accept()
            # La segunda etapa reutiliza el panel y las rutinas de seguimiento
            # existentes. Aquí tampoco se envía G-code: el arranque queda para
            # el botón RUN de la pantalla de seguimiento.
            self.mostrar_seguimiento_en_area(contenido)

        continuar.clicked.connect(abrir_seguimiento)
        dialog.exec()

    def mostrar_seguimiento_en_area(self, contenido):
        """Abre una ventana independiente de seguimiento, sin duplicar el dibujo en la pantalla principal."""
        existente = getattr(self, "tracking_dialog", None)
        if existente is not None:
            existente.show()
            existente.raise_()
            existente.activateWindow()
            return

        self.tracking_content = contenido
        nombre = getattr(self, "pc_gcode_path", None) or getattr(self, "sd_selected", None) or "programa.gcode"
        self.tracking_filename = pathlib.Path(str(nombre)).name

        dialog = QDialog(self)
        dialog.setWindowTitle("SEGUIMIENTO DE G-CODE · " + self.tracking_filename)
        dialog.resize(900, 720)
        dialog.setMinimumSize(680, 520)
        dialog.setStyleSheet("QDialog{background:#142235;color:#eaf3ff;} QPushButton{color:#fff;border-radius:8px;padding:6px 7px;font-size:10px;font-weight:bold;min-height:30px;}")
        root = QVBoxLayout(dialog)
        root.setContentsMargins(12, 10, 12, 10)
        root.setSpacing(8)

        title = QLabel("SEGUIMIENTO DE G-CODE")
        title.setStyleSheet("color:#55d8f4;font-size:16px;font-weight:800;")
        root.addWidget(title)

        self.track_coords = {}
        self.track_info = QLabel(f"SEGUIMIENTO DE G-CODE: {self.tracking_filename}    LÍNEA: Esperando ejecución    AVANCE: —")
        self.track_info.setStyleSheet("color:#55d8f4;font-size:10px;padding:5px;background:#202a36;")
        root.addWidget(self.track_info)
        self.track_hint = QLabel("Trabajo preparado. La máquina permanece detenida hasta pulsar RUN.")
        self.track_hint.setStyleSheet("color:#a9bbcf;font-size:10px;")

        controls = QHBoxLayout()
        self.track_run = QPushButton("RUN")
        self.track_hold = QPushButton("HOLD")
        self.track_view_code = QPushButton("PASO A PASO")
        self.track_cancel = QPushButton("CANCELAR TRABAJO")
        self.track_close = QPushButton("CERRAR")
        self.track_run.setStyleSheet("background:#087744;border:1px solid #19a568;")
        self.track_hold.setStyleSheet("background:#45443d;border:1px solid #777064;")
        self.track_view_code.setStyleSheet("background:#24445b;border:1px solid #3d7898;")
        self.track_cancel.setStyleSheet("background:#482b37;border:1px solid #865064;")
        self.track_close.setStyleSheet("background:#3b4654;border:1px solid #687b8f;")
        self.track_run.clicked.connect(self.iniciar_programa)
        self.track_hold.clicked.connect(self.pausar_programa_sd)
        self.track_view_code.clicked.connect(self.mostrar_codigo_trabajo)
        self.track_cancel.clicked.connect(self.detener_todo_usuario)
        self.track_close.clicked.connect(dialog.close)
        # Los cinco controles quedan alineados en una única fila,
        # con el mismo ancho y una altura compacta para evitar amontonamiento.
        controls.setSpacing(8)
        controls.addWidget(self.track_run, 1)
        controls.addWidget(self.track_hold, 1)
        controls.addWidget(self.track_cancel, 1)
        controls.addWidget(self.track_view_code, 1)
        controls.addWidget(self.track_close, 1)
        root.addLayout(controls)

        plot_frame = QFrame()
        plot_frame.setStyleSheet("QFrame{background:#07121d;border:1px solid #30465b;border-radius:8px;}")
        plot_layout = QVBoxLayout(plot_frame)
        plot_layout.setContentsMargins(7, 7, 7, 7)
        plot_title = QLabel("VISTA DEL RECORRIDO XY · RATÓN: ARRASTRAR PARA DESPLAZAR · RUEDA: ZOOM")
        plot_title.setStyleSheet("color:#9db2c8;font-size:10px;font-weight:bold;")
        plot_layout.addWidget(plot_title)
        plot = VistaPreviaGCode()
        plot.cargar(contenido)
        plot_layout.addWidget(plot, 1)
        self.track_plot = plot
        root.addWidget(plot_frame, 1)

        self.tracking_dialog = dialog
        self.tracking_widget = dialog
        dialog.finished.connect(self._seguimiento_cerrado)
        self.actualizar_habilitacion()
        dialog.show()

    def _seguimiento_cerrado(self, resultado=0):
        """Permite volver a abrir el seguimiento sin alterar la vista previa principal."""
        self.tracking_dialog = None
        self.tracking_widget = None
        for nombre in ("track_coords", "track_info", "track_hint", "track_run", "track_hold", "track_view_code", "track_cancel", "track_close", "track_plot"):
            if hasattr(self, nombre):
                delattr(self, nombre)

    def abrir_blk_desde_principal(self):
        """Abre BLK solo cuando el muestreo ha finalizado correctamente."""
        muestreo_ok = bool(
            getattr(self, "pc_gcode_compensated", False)
            and not getattr(self, "pc_gcode_execution_blocked", False)
        )
        if not muestreo_ok:
            self.aviso.setText("BLK bloqueado: primero termina el muestreo y activa el G-code compensado.")
            return
        if getattr(self, "pc_gcode_execution_blocked", False):
            self.aviso.setText("BLK bloqueado: falta generar y activar correctamente el G-code compensado.")
            return
        lineas = getattr(self, "pc_gcode_lines", None) or []
        contenido = "\n".join(lineas)
        if not contenido.strip():
            self.aviso.setText("Primero carga un fichero G-code.")
            return
        if not self.serial_port or not self.serial_port.is_open:
            self.aviso.setText("Conecta primero con FluidNC por USB.")
            return
        self.tracking_content = contenido
        self.tracking_filename = pathlib.Path(
            getattr(self, "pc_gcode_path", None) or getattr(self, "sd_selected", None) or "programa.gcode"
        ).name
        self.mostrar_codigo_trabajo()

    def mostrar_codigo_trabajo(self):
        """Abre la ventana PASO A PASO comenzando por la primera línea si no hay un bloque en curso."""
        # Si se cerró la ventana después de ejecutar varios bloques, al volver a
        # abrirla se reinicia el cursor a la primera línea. Nunca se reinicia
        # mientras FluidNC está ejecutando un bloque.
        if not getattr(self, "pc_stream_waiting", False):
            if getattr(self, "pc_stream_single_step", False):
                self.pc_stream_timer.stop()
                self.pc_stream_active = False
                self.pc_stream_paused = False
                self.pc_stream_single_step = False
                self.pc_stream_index = 0
        contenido = getattr(self, "tracking_content", "") or ""
        dialog = QDialog(self)
        dialog.setWindowTitle("CÓDIGO G-CODE · " + str(getattr(self, "tracking_filename", "")))
        dialog.resize(900, 680)
        dialog.setMinimumSize(620, 420)
        root = QVBoxLayout(dialog)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(9)

        title = QLabel("PROGRAMA G-CODE")
        title.setStyleSheet("color:#55d8f4;font-size:15px;font-weight:800;")
        root.addWidget(title)

        info = QLabel(f"{getattr(self, 'tracking_filename', '')}  ·  {len(contenido.splitlines())} líneas")
        info.setStyleSheet("color:#a9bbcf;font-size:10px;padding-bottom:3px;")
        root.addWidget(info)

        editor = QPlainTextEdit()
        editor.setReadOnly(True)
        editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        editor.setPlainText(contenido)
        editor.setStyleSheet("QPlainTextEdit{background:#07121d;color:#dce8f5;font-family:Consolas;font-size:12px;border:1px solid #30465b;border-radius:7px;padding:6px;}")
        dialog.code_highlighter = ResaltadorGCode(editor.document())
        root.addWidget(editor, 1)
        self.gcode_step_editor = editor

        # Estado del modo paso a paso (se crea en esta ventana).
        self.gcode_step_status = QLabel("Preparado para ejecutar bloque a bloque.")
        self.gcode_step_status.setStyleSheet("color:#a9bbcf;font-size:10px;padding:5px;background:#202a36;border-radius:5px;")
        self.gcode_step_status.setParent(dialog)

        # Fila inferior unificada: los tres botones quedan alineados,
        # con el mismo tamaño y altura. El estado se muestra encima.
        self.gcode_step_status.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        root.addWidget(self.gcode_step_status)

        controls_row = QHBoxLayout()
        controls_row.setSpacing(10)

        self.gcode_step_button = QPushButton("PASO A PASO")
        # Icono compacto para mantener la misma altura que los otros botones.
        icono_paso = QPixmap(28, 28)
        icono_paso.fill(Qt.GlobalColor.transparent)
        pintor_icono = QPainter(icono_paso)
        pintor_icono.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pintor_icono.setPen(Qt.PenStyle.NoPen)
        pintor_icono.setBrush(QColor("#ffffff"))
        pintor_icono.drawPolygon([
            QPointF(3, 3), QPointF(19, 14), QPointF(3, 25)
        ])
        pintor_icono.setPen(QPen(QColor("#ffffff"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        pintor_icono.drawLine(QPointF(24, 3), QPointF(24, 25))
        pintor_icono.end()
        self.gcode_step_button.setIcon(QIcon(icono_paso))
        self.gcode_step_button.setIconSize(QSize(22, 22))
        self.gcode_step_button.clicked.connect(self.ejecutar_siguiente_bloque)

        self.gcode_restart_button = QPushButton("VOLVER AL INICIO")
        self.gcode_restart_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaSkipBackward))
        self.gcode_restart_button.setIconSize(QSize(22, 22))
        self.gcode_restart_button.clicked.connect(self.reiniciar_paso_a_paso)

        self.gcode_cancel_button = QPushButton("CANCELAR")
        self.gcode_cancel_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogCancelButton))
        self.gcode_cancel_button.setIconSize(QSize(22, 22))
        self.gcode_cancel_button.clicked.connect(self.cancelar_paso_a_paso)

        close = QPushButton("CERRAR")
        close.clicked.connect(dialog.accept)

        # Ancho y altura idénticos; los colores mantienen la función visual.
        estilo_comun = "border-radius:8px;padding:6px 10px;font-weight:bold;font-size:11px;min-height:42px;max-height:42px;"
        self.gcode_step_button.setStyleSheet(
            "QPushButton { background:#0754a8;color:white;border:2px solid #12bfff;" + estilo_comun + "}"
            "QPushButton:hover { background:#0868c9;border:2px solid #62dcff;}"
            "QPushButton:disabled { background:#26384d;color:#aab7c5;border:1px solid #526579;}"
        )
        self.gcode_restart_button.setStyleSheet(
            "QPushButton { background:#28543d;color:white;border:2px solid #55a878;" + estilo_comun + "}"
            "QPushButton:hover { background:#326b4c;}"
            "QPushButton:disabled { background:#26384d;color:#aab7c5;border:1px solid #526579;}"
        )
        self.gcode_cancel_button.setStyleSheet(
            "QPushButton { background:#482b37;color:white;border:2px solid #a34b62;" + estilo_comun + "}"
            "QPushButton:hover { background:#603444;}"
            "QPushButton:disabled { background:#26384d;color:#aab7c5;border:1px solid #526579;}"
        )
        close.setStyleSheet(
            "QPushButton { background:#24445b;color:white;border:2px solid #3d7898;" + estilo_comun + "}"
            "QPushButton:hover { background:#2a5872;}"
        )
        for boton in (self.gcode_step_button, self.gcode_restart_button, self.gcode_cancel_button):
            boton.setFixedSize(160, 44)
            controls_row.addWidget(boton)

        # CERRAR queda separado a la derecha, dejando juntos los controles
        # de ejecución paso a paso y cancelación.
        controls_row.addStretch(1)
        close.setFixedSize(160, 44)
        controls_row.addWidget(close)

        root.addLayout(controls_row)
        dialog.setStyleSheet("QDialog{background:#142235;color:#eaf3ff;}")

        dialog.exec()

    def resaltar_linea_gcode(self, indice):
        """Marca con una banda la línea que se está enviando a FluidNC."""
        editor = getattr(self, "gcode_step_editor", None)
        if editor is None:
            return
        try:
            cursor = editor.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            cursor.movePosition(cursor.MoveOperation.Down, cursor.MoveMode.MoveAnchor, max(0, int(indice)))
            selection = QTextEdit.ExtraSelection()
            selection.cursor = cursor
            selection.format.setBackground(QColor("#66551a"))
            selection.format.setForeground(QColor("#fff2b2"))
            selection.format.setProperty(QTextCharFormat.Property.FullWidthSelection, True)
            editor.setExtraSelections([selection])
            editor.setTextCursor(cursor)
            editor.ensureCursorVisible()
        except Exception:
            pass

    def ejecutar_siguiente_bloque(self):
        """Envía un único bloque G-code y espera su confirmación antes del siguiente."""
        if getattr(self, "pc_gcode_execution_blocked", False):
            self.gcode_step_status.setText("RUN bloqueado: falta un G-code compensado validado y activo.")
            return
        if not self.pc_gcode_lines:
            self.gcode_step_status.setText("Carga primero un archivo G-code desde el PC.")
            return
        if not self.serial_port or not self.serial_port.is_open:
            self.gcode_step_status.setText("No hay conexión USB con FluidNC.")
            return
        if not self.pc_stream_active:
            if not self.machine_state.lower().startswith("idle"):
                self.gcode_step_status.setText(f"FluidNC debe estar en IDLE. Estado: {self.machine_state}.")
                return
            self.pc_stream_index = 0
            self.pc_stream_active = True
            self.pc_stream_waiting = False
            self.pc_stream_paused = True
            self.pc_stream_single_step = True
            self.pc_stream_start_pos = getattr(self, "ultima_posicion_trabajo", [0.0, 0.0, 0.0])[:]
            self.pc_program_origin_active = True
            self.timer_estado.start(100)
        elif not self.pc_stream_single_step:
            self.gcode_step_status.setText("Hay una ejecución automática activa. Cancélala o espera a que termine.")
            return
        if self.pc_stream_waiting:
            self.gcode_step_status.setText("FluidNC todavía está ejecutando el bloque anterior.")
            return
        self.pc_stream_paused = False
        self.gcode_step_button.setEnabled(False)
        self.gcode_step_status.setText("Enviando siguiente bloque a FluidNC…")
        self.enviar_siguiente_linea_pc()

    def reiniciar_paso_a_paso(self):
        """Vuelve el cursor del paso a paso a la primera línea del G-code.

        No mueve los ejes ni pone a cero las coordenadas de la máquina.
        Solo reinicia el punto desde el que se enviarán los bloques.
        """
        if self.pc_stream_waiting:
            self.gcode_step_status.setText(
                "FluidNC todavía está ejecutando el bloque actual. Espera a que termine o pulsa CANCELAR."
            )
            return
        if self.pc_stream_active and not self.pc_stream_single_step:
            self.gcode_step_status.setText(
                "Hay una ejecución automática activa. Deténla antes de volver al inicio."
            )
            return
        self.pc_stream_active = False
        self.pc_stream_paused = False
        self.pc_stream_single_step = False
        self.pc_stream_index = 0
        self.pc_stream_waiting = False
        self.pc_stream_timer.stop()
        self.resaltar_linea_gcode(0)
        if hasattr(self, "track_plot"):
            try:
                self.track_plot.cargar(getattr(self, "tracking_content", "") or "")
            except Exception:
                pass
        self.gcode_step_button.setEnabled(True)
        self.gcode_step_status.setText(
            "Cursor devuelto al principio. Pulsa PASO A PASO para empezar desde la primera línea."
        )

    def cancelar_paso_a_paso(self):
        """Cancela el modo paso a paso y vacía el trabajo pendiente en FluidNC."""
        if not self.serial_port or not self.serial_port.is_open:
            self.gcode_step_status.setText("No hay conexión USB con FluidNC.")
            return
        if self.pc_stream_active and self.pc_stream_single_step:
            self.detener_stream_pc("Modo paso a paso cancelado.")
        else:
            self.gcode_step_status.setText("No hay una ejecución paso a paso activa.")
        self.pc_stream_single_step = False
        self.gcode_step_button.setEnabled(True)

    def iniciar_programa(self):
        muestreo_ok = bool(
            getattr(self, "pc_gcode_compensated", False)
            and not getattr(self, "pc_gcode_execution_blocked", False)
        )
        if not muestreo_ok:
            self._mensaje_seguimiento("RUN bloqueado: primero termina el muestreo y activa el G-code compensado.")
            return
        if getattr(self, "pc_gcode_execution_blocked", False):
            self._mensaje_seguimiento("RUN bloqueado: no hay un G-code compensado validado y activo.")
            return
        # START de la pantalla principal ejecuta directamente el G-code activo.
        # No abre ni crea la ventana secundaria de seguimiento.
        contenido_activo = "\n".join(getattr(self, "pc_gcode_lines", []) or [])
        if contenido_activo.strip() and getattr(self, "workspace_main_plot", None) is not None:
            self.workspace_main_plot.cargar(contenido_activo)
        self.tracking_filename = pathlib.Path(
            getattr(self, "pc_gcode_path", None) or getattr(self, "sd_selected", None) or "programa.gcode"
        ).name
        if self.pc_stream_active and self.pc_stream_paused:
            # RUN siempre debe continuar en modo automático, incluso si la
            # ejecución pausada se había iniciado desde PASO A PASO.
            # Sin este cambio, el ACK de la siguiente línea vuelve a pausar
            # el envío porque pc_stream_single_step permanece True.
            self.pc_stream_single_step = False
            self.pc_stream_paused = False
            if hasattr(self, "track_run"):
                self.track_run.setEnabled(False)
            self.enviar_siguiente_linea_pc()
            return
        if not self.pc_gcode_lines:
            self.iniciar_programa_sd()
            return
        if not self.serial_port or not self.serial_port.is_open:
            self._mensaje_seguimiento("No hay conexión USB con FluidNC."); return
        if not self.machine_state.lower().startswith("idle"):
            self._mensaje_seguimiento(f"La máquina debe estar en IDLE. Estado: {self.machine_state}."); return
        # La lista pc_gcode_lines es el programa activo. Tras el muestreo contiene
        # el Apcb verificado; no se vuelve a consultar pc_gcode_source_lines.
        self.pc_stream_index = 0
        if hasattr(self, "track_plot") and getattr(self, "tracking_content", ""):
            self.track_plot.cargar(self.tracking_content)
        self.pc_stream_active = True
        self.pc_stream_waiting = False
        self.pc_stream_paused = False
        self.pc_stream_single_step = False
        # Origen relativo del programa: no modifica el cero físico/de trabajo.
        self.pc_stream_start_pos = getattr(self, "ultima_posicion_trabajo", [0.0, 0.0, 0.0])[:]
        self.pc_program_origin_active = True
        for eje in ("X", "Y", "Z"):
            if eje in getattr(self, "track_coords", {}):
                self.track_coords[eje].setText("0.000")
        # El sondeo de estado permanece activo durante el envío para actualizar
        # las coordenadas y el recorrido en tiempo real.
        self.timer_estado.start(100)
        if hasattr(self, "track_run"):
            self.track_run.setEnabled(False)
        self._mensaje_seguimiento("Enviando G-code desde el PC por USB…")
        self.enviar_siguiente_linea_pc()

    def enviar_siguiente_linea_pc(self):
        if not self.pc_stream_active or self.pc_stream_paused or self.pc_stream_waiting:
            return
        while self.pc_stream_index < len(self.pc_gcode_lines):
            raw = self.pc_gcode_lines[self.pc_stream_index].strip()
            self.pc_stream_index += 1
            clean = raw.split(";", 1)[0].strip()
            clean = re.sub(r"\([^)]*\)", "", clean).strip()
            if not clean or clean == "%":
                continue
            try:
                # Indica al dibujo qué línea del archivo del PC está activa.
                # Las consultas de estado aportan después la posición XY real
                # para colorear parcialmente el segmento mientras se mueve.
                if hasattr(self, "track_plot"):
                    self.track_plot.actualizar_progreso(self.pc_stream_index)
                if getattr(self, "workspace_main_plot", None) is not None:
                    self.workspace_main_plot.actualizar_progreso(self.pc_stream_index)
                # CR/LF es aceptado por los controladores serie compatibles
                # con FluidNC/GRBL y evita depender del fin de línea del editor.
                self.escribir_serie((clean + "\r\n").encode("ascii"))
                self.serial_port.flush()
                self.resaltar_linea_gcode(self.pc_stream_index - 1)
                self.pc_stream_waiting = True
                self.pc_stream_timer.start(10000)
                self.actualizar_progreso_pc()
                return
            except Exception as e:
                self.detener_stream_pc(f"Error enviando G-code: {e}"); return
        self.pc_stream_active = False
        self.pc_stream_waiting = False
        self.pc_stream_single_step = False
        self.pc_stream_timer.stop()
        self.timer_estado.start(100)
        if hasattr(self, "track_run"):
            self.track_run.setEnabled(True)
        self._mensaje_seguimiento("Ejecución del archivo enviada y confirmada por el controlador.")

    def actualizar_progreso_pc(self):
        total = max(1, len(self.pc_gcode_lines))
        pct = min(100, int(self.pc_stream_index * 100 / total))
        if hasattr(self, "track_info"):
            self.track_info.setText(f"SEGUIMIENTO DE G-CODE: {self.tracking_filename}    LÍNEA: {self.pc_stream_index}/{total}    AVANCE: {pct}%")

    def pc_stream_timeout(self):
        if self.pc_stream_active and self.pc_stream_waiting:
            self.detener_stream_pc(f"Sin respuesta de FluidNC en la línea {self.pc_stream_index}.")

    def detener_stream_pc(self, mensaje):
        self.pc_stream_active = False
        self.pc_stream_waiting = False
        self.pc_stream_paused = False
        self.pc_stream_single_step = False
        self.pc_stream_timer.stop()
        self.pc_cancel_timer.stop()
        if self.serial_port and self.serial_port.is_open:
            try: self.escribir_serie(b"\x18")
            except Exception: pass
            self.timer_estado.start(100)
        if hasattr(self, "track_run"): self.track_run.setEnabled(True)
        if hasattr(self, "track_hint"): self.track_hint.setText(mensaje)

    def iniciar_programa_sd(self):
        if not self.serial_port or not self.serial_port.is_open:
            self._mensaje_seguimiento("No hay conexión USB con FluidNC."); return
        if not self.machine_state.lower().startswith("idle"):
            self._mensaje_seguimiento(f"La máquina debe estar en IDLE. Estado: {self.machine_state}."); return
        ruta = (self.tracking_filename or "").strip().replace("\\", "/")
        if not ruta.startswith("/"): ruta = "/" + ruta
        try:
            self.sd_run_pending = True
            self.escribir_serie(("$SD/Run=" + ruta + "\n").encode("utf-8"))
            self._mensaje_seguimiento("Orden de ejecución enviada a la microSD.")
        except Exception as e:
            self._mensaje_seguimiento(f"Error iniciando archivo SD: {e}")

    def pausar_programa_sd(self):
        if self.pc_stream_active:
            self.pc_stream_paused = True
            if self.serial_port and self.serial_port.is_open:
                self.escribir_serie(b"!")
            self._mensaje_seguimiento("Pausa solicitada. Pulsa RUN para reanudar.")
            if hasattr(self, "track_run"):
                self.track_run.setEnabled(True)
            return
        if self.serial_port and self.serial_port.is_open:
            try:
                self.escribir_serie(b"!")
                self._mensaje_seguimiento("Pausa solicitada (HOLD).")
            except Exception as e:
                self._mensaje_seguimiento(f"Error al pausar: {e}")
        else:
            self._mensaje_seguimiento("Sin conexión USB: no se puede pausar.")

    def cancelar_stream_pc_controlado(self):
        """Cancela el envío desde PC sin resetear FluidNC mientras aún frena."""
        if not self.serial_port or not self.serial_port.is_open:
            self._mensaje_seguimiento("Sin conexión USB: no se puede cancelar.")
            return
        if not self.pc_stream_active:
            self._mensaje_seguimiento("No hay ningún trabajo del PC en ejecución.")
            return

        # Detener inmediatamente el envío de nuevas líneas desde el PC.
        self.pc_stream_active = False
        self.pc_stream_waiting = False
        self.pc_stream_paused = False
        self.pc_stream_single_step = False
        self.pc_stream_timer.stop()
        self.pc_cancel_timer.stop()
        self.pc_cancel_phase = "wait_hold"
        if hasattr(self, "track_run"):
            self.track_run.setEnabled(True)
        if hasattr(self, "track_info"):
            self.track_info.setText(
                f"SEGUIMIENTO DE G-CODE: {self.tracking_filename}    LÍNEA: Cancelando    AVANCE: —"
            )
        try:
            # Feed Hold primero. FluidNC informa Hold:1 mientras frena y
            # Hold:0 cuando ya está completamente detenido. Solo entonces
            # se envía Ctrl-X para vaciar el movimiento pendiente.
            self.escribir_serie(b"!")
            self.timer_estado.start(100)
            self.pc_cancel_timer.start(7000)
            self._mensaje_seguimiento("Deteniendo trabajo… esperando a que FluidNC complete HOLD.")
        except Exception as e:
            self.pc_cancel_phase = None
            self.pc_cancel_timer.stop()
            self._mensaje_seguimiento(f"No se pudo detener el trabajo: {e}")

    def procesar_estado_cancelacion_pc(self):
        """Avanza la cancelación según los estados reales comunicados por FluidNC."""
        phase = self.pc_cancel_phase
        if not phase:
            return
        state = (self.machine_state or "").strip().lower()

        if phase == "wait_hold":
            if state == "hold:0":
                try:
                    self.escribir_serie(b"\x18")
                    self.pc_cancel_phase = "wait_idle"
                    self.pc_cancel_timer.start(7000)
                    self._mensaje_seguimiento("Movimiento detenido. Finalizando cancelación…")
                except Exception as e:
                    self.pc_cancel_phase = None
                    self.pc_cancel_timer.stop()
                    self._mensaje_seguimiento(f"Error finalizando la cancelación: {e}")
            elif state.startswith(("alarm", "error")):
                self.pc_cancel_phase = None
                self.pc_cancel_timer.stop()
                self._mensaje_seguimiento(
                    f"FluidNC informó {self.machine_state} durante la cancelación. Revisa el controlador."
                )

        elif phase == "wait_idle":
            if state == "idle":
                self.pc_cancel_phase = None
                self.pc_cancel_timer.stop()
                self.timer_estado.start(100)
                if hasattr(self, "track_info"):
                    self.track_info.setText(
                        f"SEGUIMIENTO DE G-CODE: {self.tracking_filename}    LÍNEA: Cancelado    AVANCE: —"
                    )
                self._mensaje_seguimiento(
                    "Trabajo cancelado. FluidNC está en IDLE y listo para otro programa."
                )
            elif state.startswith(("alarm", "error")):
                self.pc_cancel_phase = None
                self.pc_cancel_timer.stop()
                self.timer_estado.start(100)
                self._mensaje_seguimiento(
                    f"FluidNC terminó la cancelación en {self.machine_state}. Comprueba el estado antes de continuar."
                )

    def pc_cancel_timeout(self):
        if not self.pc_cancel_phase:
            return
        phase = self.pc_cancel_phase
        self.pc_cancel_phase = None
        self.timer_estado.start(100)
        if phase == "wait_hold":
            self._mensaje_seguimiento(
                "No se recibió Hold:0 a tiempo. No se envió RESET; la máquina puede seguir en proceso de parada. Comprueba FluidNC."
            )
        else:
            self._mensaje_seguimiento(
                "FluidNC no confirmó IDLE después de cancelar. Comprueba el estado antes de iniciar otro trabajo."
            )

    def detener_todo_usuario(self):
        """STOP común para joystick y ventana de ejecución; nunca pausa."""
        actuacion = False
        try:
            if getattr(self, "probe_active", False):
                self.detener_palpado()
                actuacion = True
            if getattr(self, "pc_stream_active", False):
                self.cancelar_stream_pc_controlado()
                actuacion = True
            if getattr(self, "continuous_active", False) or getattr(self, "jog_active", False):
                self.detener_jog_continuo("STOP: movimiento manual detenido")
                actuacion = True
            if not actuacion:
                self._mensaje_seguimiento("STOP recibido: no hay ninguna operación activa.")
        except Exception as e:
            self._mensaje_seguimiento(f"Error al ejecutar STOP: {e}")

    def cancelar_programa_sd(self):
        # El botón STOP de ejecución comparte exactamente la función del joystick.
        self.detener_todo_usuario()

    def borrar_archivo_sd(self):
        if not self.sd_selected or self.sd_mode is not None:
            return
        answer = QMessageBox.question(self.sd_dialog, "BORRAR ARCHIVO", f"¿Seguro que quieres borrar {self.sd_selected} de la microSD?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.sd_mode = "delete"
        self.sd_status.setText(f"Solicitando borrado de {self.sd_selected}…")
        try:
            self.escribir_serie(("$SD/Delete=" + self.sd_selected + "\n").encode("ascii"))
            self.sd_timer.start(5000)
        except Exception as e:
            self.sd_mode = None
            self.sd_status.setText(f"No se pudo solicitar el borrado: {e}")




    def abrir_ventana_palpado(self):
        # V3.70: interceptar el botón verde ANTES de abrir la ventana de palpado.
        # Consultar WPos fresca; si no está a cero, ofrecer ZERO ALL o cancelar.
        marca_anterior = getattr(self, "ultima_coordenada_status_time", None)
        try:
            self.enviar_consulta_estado()
        except Exception as exc:
            QMessageBox.warning(self, "Coordenadas no disponibles",
                f"No se pudo solicitar el estado actual a FluidNC.\n{exc}\n\nNo se abrirá el muestreo.")
            return
        espera = {"ticks": 0}

        def comprobar_estado_boton_verde():
            espera["ticks"] += 1
            marca = getattr(self, "ultima_coordenada_status_time", None)
            wpos = getattr(self, "ultima_wpos", None)
            reciente = (marca is not None and (marca_anterior is None or marca > marca_anterior)
                        and time.monotonic() - marca <= 1.5)
            if reciente and wpos is not None and len(wpos) >= 3:
                try:
                    xyz = [float(v) for v in wpos[:3]]
                except (ValueError, TypeError):
                    xyz = None
                if xyz is None or not all(math.isfinite(v) for v in xyz):
                    QMessageBox.warning(self, "Coordenadas inválidas", "No se pudo interpretar una lectura válida de WPos X/Y/Z. No se abrirá el muestreo.")
                    return
                if any(abs(v) > 0.005 for v in xyz):
                    pregunta = QMessageBox(self)
                    pregunta.setWindowTitle("AUTOLEVELER PCB · POSICIÓN")
                    pregunta.setIcon(QMessageBox.Icon.Warning)
                    pregunta.setText("<b>Las coordenadas de trabajo no están a cero</b>")
                    pregunta.setInformativeText(
                        f"<div style='font-size:14px;color:#dbe7f3;'>" 
                        f"<table cellpadding='7' cellspacing='4' style='background:#17283b;border:1px solid #398fbd;border-radius:10px;'>"
                        f"<tr><td><b style='color:#55d7ff;'>X</b></td><td style='color:#ffffff;font-weight:700;'>{xyz[0]:+.3f} mm</td></tr>"
                        f"<tr><td><b style='color:#55d7ff;'>Y</b></td><td style='color:#ffffff;font-weight:700;'>{xyz[1]:+.3f} mm</td></tr>"
                        f"<tr><td><b style='color:#55d7ff;'>Z</b></td><td style='color:#ffffff;font-weight:700;'>{xyz[2]:+.3f} mm</td></tr></table>"
                        "<br>¿Desea poner X, Y y Z a cero antes de abrir el muestreo?"
                        "<br><span style='color:#9db4c9;'>La operación redefine el cero de trabajo en la posición actual; no mueve los ejes.</span></div>")
                    pregunta.setStyleSheet("""
                        QMessageBox { background:#101b29; color:#f1f5fa; }
                        QLabel { color:#f1f5fa; font-size:14px; }
                        QPushButton { background:#26394c; color:#e4ebf1; border:1px solid #7194b1;
                                     border-radius:9px; padding:10px 16px; min-width:125px; font-weight:800; }
                        QPushButton:hover { background:#344d65; }
                    """)
                    poner_cero = pregunta.addButton("PONER X/Y/Z A CERO", QMessageBox.ButtonRole.AcceptRole)
                    poner_cero.setStyleSheet("background:#087b43;color:white;border:2px solid #36e58b;border-radius:9px;padding:10px 16px;font-weight:900;")
                    cancelar_btn = pregunta.addButton("CANCELAR", QMessageBox.ButtonRole.RejectRole)
                    cancelar_btn.setStyleSheet("background:#26394c;color:#e4ebf1;border:1px solid #7194b1;border-radius:9px;padding:10px 16px;font-weight:800;")
                    pregunta.setDefaultButton(cancelar_btn)
                    pregunta.exec()
                    if pregunta.clickedButton() is not poner_cero:
                        return
                    if getattr(self, "machine_state", None) != "Idle":
                        QMessageBox.warning(self, "Máquina ocupada", "FluidNC debe estar en Idle para poner X/Y/Z a cero.")
                        return
                    if getattr(self, "zero_pending_axis", None) or getattr(self, "zero_verify_pending", False):
                        QMessageBox.warning(self, "Puesta a cero en curso", "Espera a que termine la verificación anterior.")
                        return
                    try:
                        self.actualizar_indicador_cero_verificado(False)
                        self.zero_pending_axis = "XYZ"
                        self.zero_verify_started_at = time.monotonic()
                        self.zero_wait_message_shown = False
                        self.escribir_serie(b"G10 L20 P0 X0 Y0 Z0\n")
                        if getattr(self, "serial_port", None):
                            self.serial_port.flush()
                    except Exception as exc:
                        self.zero_pending_axis = None
                        QMessageBox.warning(self, "Error al poner a cero", str(exc))
                        return
                    verifica = {"ticks": 0}
                    def esperar_verificacion_zero():
                        verifica["ticks"] += 1
                        coords = getattr(self, "ultima_wpos", None)
                        tc = getattr(self, "ultima_coordenada_status_time", None)
                        ok = (bool(getattr(self, "zero_verified", False)) and coords is not None and tc is not None
                              and time.monotonic()-tc <= 2 and len(coords)>=3
                              and all(abs(float(v))<=0.005 for v in coords[:3])
                              and getattr(self, "machine_state", None)=="Idle"
                              and not getattr(self, "zero_verify_pending", False))
                        if ok:
                            abrir_ventana()
                        elif verifica["ticks"] >= 40:
                            QMessageBox.warning(self, "Cero no verificado", "FluidNC no confirmó X/Y/Z a cero. No se abrirá el muestreo.")
                        else:
                            QTimer.singleShot(250, esperar_verificacion_zero)
                    QTimer.singleShot(250, esperar_verificacion_zero)
                    return
                abrir_ventana()
                return
            if espera["ticks"] >= 20:
                QMessageBox.warning(self, "Coordenadas no disponibles", "FluidNC no proporcionó una lectura realtime nueva de WPos X/Y/Z. No se abrirá el muestreo.")
                return
            if not getattr(self, "status_query_pending", False):
                self.enviar_consulta_estado()
            QTimer.singleShot(150, comprobar_estado_boton_verde)

        def abrir_ventana():
            if self.ventana_palpado is None:
                self.ventana_palpado = VentanaPalpado(self)
            self.ventana_palpado.refresh()
            self.ventana_palpado.showMaximized()
            self.ventana_palpado.exec()
            self.ventana_palpado = None

        QTimer.singleShot(150, comprobar_estado_boton_verde)

    def _fila_primer_muestreo(self, momento, snapshot=None, respuesta="", prb=None,
                              z_inicial=None, nota=""):
        snapshot = dict(snapshot or {})
        fila = {
            "fecha_hora": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
            "momento": momento,
            "punto": 1 if momento in ("PRIMER_CONTACTO_PRB", "ESTADO_INMEDIATO_TRAS_PRIMER_CONTACTO", "DESPUES_RETIRADA_P1") else "",
            "respuesta_original_fluidnc": respuesta,
            "estado": snapshot.get("state", ""),
            "Z_inicial_trabajo": "" if z_inicial is None else f"{float(z_inicial):.4f}",
            "nota": nota,
        }
        for name in ("WPos", "MPos", "WCO"):
            values = snapshot.get(name)
            if values and len(values) >= 3:
                for axis, value in zip(("X", "Y", "Z"), values[:3]):
                    fila[f"{name}_{axis}"] = f"{float(value):.4f}"
        if prb:
            for axis, key in zip(("X", "Y", "Z"), ("x", "y", "z")):
                fila[f"PRB_{axis}_maquina"] = f"{float(prb[key]):.4f}"
            wco = snapshot.get("WCO")
            if wco and len(wco) >= 3:
                fila["PRB_Z_trabajo_calculada"] = f"{float(prb['z']) - float(wco[2]):.4f}"
        return fila

    def _consultar_estado_fresco_primer_contacto(self, timeout=2.0):
        """Consulta '?' justo tras el primer PRB y espera un informe nuevo de FluidNC."""
        enviado = time.monotonic()
        self.escribir_serie(b"?")
        limite = enviado + timeout
        while time.monotonic() < limite:
            if self.probe_cancel.is_set():
                raise RuntimeError("Palpado cancelado durante la lectura de diagnóstico")
            snapshot = dict(self.last_status_snapshot or {})
            if float(snapshot.get("timestamp", 0.0) or 0.0) > enviado:
                return snapshot
            time.sleep(0.01)
        raise TimeoutError("FluidNC no respondió a la consulta '?' posterior al primer contacto")

    def _consultar_estado_fresco_despues_retirada(self, timeout=15.0):
        """Espera Idle y una coordenada Z procedente de un informe '?' nuevo.

        No acepta coordenadas heredadas de instantáneas anteriores. FluidNC puede
        responder con MPos sin WPos; en ese caso WPos se calcula usando el WCO
        conocido. Si responde con WPos y se conoce WCO, también se obtiene MPos.
        La lectura solo se devuelve cuando el informe fresco contiene posición
        utilizable y el estado es Idle.
        """
        limite = time.monotonic() + timeout
        ultimo_envio = 0.0
        ultimo_estado = "desconocido"
        ultimo_raw = ""
        while time.monotonic() < limite:
            if self.probe_cancel.is_set():
                raise RuntimeError("Palpado cancelado durante la lectura posterior a la retirada Z")
            ahora = time.monotonic()
            if ahora - ultimo_envio >= 0.25:
                ultimo_envio = ahora
                enviado = ahora
                self.escribir_serie(b"?")
            snapshot = dict(self.last_status_snapshot or {})
            marca = float(snapshot.get("timestamp", 0.0) or 0.0)
            estado = str(snapshot.get("state", "")).strip().lower()
            ultimo_estado = estado or ultimo_estado
            raw = str(snapshot.get("raw_line", "") or "")
            if marca >= enviado and estado == "idle" and raw:
                ultimo_raw = raw
                campos = {}
                for parte in raw.strip().strip("<>").split("|"):
                    if ":" in parte:
                        clave, valor = parte.split(":", 1)
                        campos[clave.strip()] = valor.strip()

                def vector(nombre):
                    texto = campos.get(nombre)
                    if not texto:
                        return None
                    try:
                        valores = [float(v) for v in texto.split(",")[:3]]
                        if len(valores) == 3 and all(math.isfinite(v) for v in valores):
                            return valores
                    except (ValueError, TypeError):
                        pass
                    return None

                # Solo coordenadas del informe recién recibido; nunca usar las
                # coordenadas heredadas que mantiene last_status_snapshot.
                wpos = vector("WPos")
                mpos = vector("MPos")
                wco = vector("WCO")
                if wco is None:
                    wco_actual = getattr(self, "last_wco", None)
                    if wco_actual is not None and len(wco_actual) >= 3:
                        wco = [float(v) for v in wco_actual[:3]]
                if wpos is None and mpos is not None and wco is not None:
                    wpos = [mpos[i] - wco[i] for i in range(3)]
                if mpos is None and wpos is not None and wco is not None:
                    mpos = [wpos[i] + wco[i] for i in range(3)]
                if wpos is not None and mpos is not None:
                    snapshot["WPos"] = wpos
                    snapshot["MPos"] = mpos
                    if wco is not None:
                        snapshot["WCO"] = wco
                    snapshot["coordenadas_frescas"] = True
                    snapshot["origen_wpos"] = "WPos directa" if vector("WPos") is not None else "MPos - WCO"
                    snapshot["origen_mpos"] = "MPos directa" if vector("MPos") is not None else "WPos + WCO"
                    return snapshot
            time.sleep(0.025)
        raise TimeoutError(
            f"FluidNC no proporcionó una posición Z válida en un informe nuevo con estado Idle "
            f"tras {timeout:.0f} s (último estado: {ultimo_estado}; última respuesta: {ultimo_raw or 'sin respuesta'}). "
            "No se registró una altura de retirada ni se continuó al siguiente punto."
        )

    def _esperar_retirada_automatica(self, numero_punto):
        """Espera un estado FluidNC nuevo en Idle y devuelve sus coordenadas reales."""
        with self.probe_state_lock:
            self.probe_state_data["message"] = (
                f"P{numero_punto}: retirada ejecutada; esperando Idle y leyendo Z de máquina…"
            )
        snapshot = self._consultar_estado_fresco_despues_retirada(timeout=30.0)
        mpos = snapshot.get("MPos") or []
        wpos = snapshot.get("WPos") or []
        if len(mpos) < 3 or len(wpos) < 3:
            raise RuntimeError(
                f"P{numero_punto}: FluidNC indicó Idle, pero faltan coordenadas MPos/WPos válidas"
            )
        with self.probe_state_lock:
            self.probe_state_data["message"] = (
                f"P{numero_punto}: retirada registrada automáticamente; "
                f"MPos Z={float(mpos[2]):+.4f} mm"
            )
        _logger.info(
            "P%s retirada automática confirmada en Idle: MPos Z=%+.4f mm, WPos Z=%+.4f mm",
            numero_punto, float(mpos[2]), float(wpos[2])
        )
        return snapshot

    def _registrar_evento_diagnostico(self, evento, punto=None, prb=None, wco_inicio=None, z_inicial=None, nota=""):
        """Guarda una instantánea de FluidNC y, si existe, el contacto PRB exacto.

        La telemetría de estado es la última respuesta '?' recibida; PRB contiene
        la posición de máquina del contacto. Se conservan ambas fuentes y sus
        marcas temporales para no confundirlas.
        """
        instante = time.time()
        snapshot = dict(self.last_status_snapshot or {})
        fila = {
            "fecha_hora": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(instante)),
            "timestamp_unix": f"{instante:.3f}",
            "evento": str(evento),
            "punto": "" if punto is None else int(punto),
            "estado_fluidnc": snapshot.get("state", ""),
            "edad_estado_s": "",
            "WPos_X": "", "WPos_Y": "", "WPos_Z": "",
            "MPos_X": "", "MPos_Y": "", "MPos_Z": "",
            "WCO_X": "", "WCO_Y": "", "WCO_Z": "",
            "PRB_MPos_X": "", "PRB_MPos_Y": "", "PRB_MPos_Z": "",
            "WCO_inicio_X": "", "WCO_inicio_Y": "", "WCO_inicio_Z": "",
            "Z_inicial_trabajo_mm": "" if z_inicial is None else f"{float(z_inicial):.4f}",
            "nota": str(nota or ""),
        }
        status_ts = snapshot.get("timestamp")
        if status_ts is not None:
            fila["edad_estado_s"] = f"{max(0.0, time.monotonic() - status_ts):.3f}"
        for nombre, prefijo in (("WPos", "WPos"), ("MPos", "MPos"), ("WCO", "WCO")):
            valores = snapshot.get(nombre)
            if valores and len(valores) >= 3:
                for eje, valor in zip(("X", "Y", "Z"), valores[:3]):
                    fila[f"{prefijo}_{eje}"] = f"{float(valor):.4f}"
        if prb:
            for eje, valor in zip(("X", "Y", "Z"), (prb.get("x"), prb.get("y"), prb.get("z"))):
                fila[f"PRB_MPos_{eje}"] = f"{float(valor):.4f}"
        if wco_inicio:
            for eje, valor in zip(("X", "Y", "Z"), wco_inicio):
                fila[f"WCO_inicio_{eje}"] = f"{float(valor):.4f}"
        with self.probe_state_lock:
            self.probe_diagnostic_events.append(fila)

    def iniciar_palpado(self, config):
        if self.probe_active:
            return {"ok": False, "error": "Ya hay un palpado en curso"}
        try:
            cfg = {k: float(config[k]) for k in ("originX", "originY", "sizeX", "sizeY", "betweenProbeZ", "depth", "feed", "xyFeed")}
            nx, ny = int(config["countX"]), int(config["countY"])
            if not (2 <= nx <= 51 and 2 <= ny <= 51):
                raise ValueError("La matriz debe tener entre 2 y 51 puntos por eje")
            if cfg["sizeX"] <= 0 or cfg["sizeY"] <= 0:
                raise ValueError("Las dimensiones X e Y deben ser positivas")
            if cfg["betweenProbeZ"] <= 0 or cfg["depth"] <= 0 or cfg["depth"] > 50:
                raise ValueError("La retirada entre puntos debe ser positiva y el recorrido de G38.2 no puede superar 50 mm")
            if cfg["feed"] <= 0 or cfg["feed"] > 500:
                raise ValueError("Velocidad de palpado Z no válida (máximo 500 mm/min)")
            if cfg["xyFeed"] <= 0 or cfg["xyFeed"] > 5000:
                raise ValueError("Velocidad X/Y no válida (máximo 5000 mm/min)")
            if nx > 51 or ny > 51:
                raise ValueError(f"La matriz calculada es de {nx} × {ny}. Aumenta la separación entre puntos para no superar 51 por eje.")
            if not self.serial_port or not self.serial_port.is_open:
                raise RuntimeError("No hay conexión COM")
            if self.machine_state != "Idle":
                raise RuntimeError(f"La máquina debe estar en Idle; estado actual: {self.machine_state}")
            if self.last_status_time is None or time.monotonic() - self.last_status_time > 2:
                raise RuntimeError("No hay un informe reciente de FluidNC")
            if not self.pines_estado_conocido:
                raise RuntimeError("Todavía no se ha confirmado el estado de la entrada Probe")
            if self.probe_pin_active:
                raise RuntimeError("La sonda está activada. Déjala libre antes de iniciar")
            if self.last_wco is None:
                raise RuntimeError("FluidNC todavía no ha comunicado WCO; espera un instante y vuelve a intentar")
            if self.ultima_wpos is None or self.ultima_coordenada_status_time is None or time.monotonic() - self.ultima_coordenada_status_time > 2:
                raise RuntimeError("No hay una WPos Z reciente para guardar la altura inicial. Pulsa ACTUALIZAR COORDENADAS y vuelve a intentar")
            initial_work_z = float(self.ultima_wpos[2])
            if not math.isfinite(initial_work_z):
                raise RuntimeError("La coordenada inicial WPos Z no es válida")
            if self.zero_all_on_connect_pending or self.zero_pending_axis:
                raise RuntimeError("La puesta a cero inicial aún no ha terminado. Espera la confirmación de FluidNC")
            if (self.pc_stream_active or self.sd_mode or self.sd_run_pending or self.jog_active
                    or self.continuous_active or self.reading_settings or self.saving_settings):
                raise RuntimeError("Hay otra operación activa en la CNC")
            wco = tuple(self.last_wco)
            points = []
            # Recorrido por filas: comienza abajo a la izquierda y avanza X.
            # Las filas alternas evitan un retorno largo al inicio de cada fila.
            for row in range(ny):
                cols = range(nx) if row % 2 == 0 else range(nx - 1, -1, -1)
                for col in cols:
                    points.append((cfg["originX"] + cfg["sizeX"] * col / (nx - 1),
                                   cfg["originY"] + cfg["sizeY"] * row / (ny - 1)))
            # Vaciar colas antiguas solo antes de tomar el control exclusivo.
            for q in (self.probe_reply_queue, self.probe_report_queue):
                while True:
                    try: q.get_nowait()
                    except queue.Empty: break
            self.probe_cancel.clear()
            self.probe_paused = False
            self.probe_active = True
            with self.probe_state_lock:
                self.probe_state_data = {"running": True, "done": 0, "total": len(points), "results": [], "completed_successfully": False, "reference_z": None, "first_contact_mpos_z": None, "final_mpos_z": None, "mpos_z_delta": None, "message": "Preparando palpado", "z_reference_status": "pending"}
                self.probe_diagnostic_events = []
                self.primer_muestreo_records = []
                snapshot_inicio = dict(self.last_status_snapshot or {})
                self.primer_muestreo_records.append(self._fila_primer_muestreo(
                    "ANTES_DEL_PRIMER_PALPADO", snapshot_inicio,
                    respuesta=snapshot_inicio.get("raw_line", ""),
                    nota="Estado más reciente antes de iniciar los movimientos de palpado."
                ))
            self.probe_worker = threading.Thread(target=self._trabajador_palpado, args=(cfg, points, wco, initial_work_z), daemon=True)
            self.probe_worker.start()
            self.actualizar_habilitacion()
            return {"ok": True, "total": len(points)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def _enviar_y_esperar_palpado(self, command, timeout=30, expect_probe=False):
        if self.probe_cancel.is_set():
            raise RuntimeError("Palpado cancelado")
        if not self.serial_port or not self.serial_port.is_open:
            raise RuntimeError("Conexión serie perdida")
        _logger.info("PALPADO TX: %s", command)
        self.escribir_serie((command + "\n").encode("ascii"))
        deadline = time.monotonic() + timeout
        ack = False
        report = None
        while time.monotonic() < deadline:
            if self.probe_cancel.is_set():
                raise RuntimeError("Palpado cancelado por el usuario")
            if self.probe_paused:
                time.sleep(0.05)
                continue
            try:
                line = self.probe_reply_queue.get(timeout=0.05)
                _logger.info("PALPADO RX: %s", line)
                low = line.lower()
                if low.startswith(("error:", "alarm:")):
                    raise RuntimeError("FluidNC: " + line)
                if low == "ok":
                    ack = True
            except queue.Empty:
                pass
            if expect_probe and report is None:
                try:
                    raw = self.probe_report_queue.get_nowait()
                    _logger.info("PALPADO PRB: %s", raw)
                    m = re.search(r"\[PRB:([-+0-9.eE]+),([-+0-9.eE]+),([-+0-9.eE]+):([01])\]", raw)
                    if not m:
                        raise RuntimeError("Informe [PRB] no válido: " + raw)
                    report = {"x": float(m.group(1)), "y": float(m.group(2)), "z": float(m.group(3)), "success": m.group(4) == "1", "raw": raw}
                    if not report["success"]:
                        raise RuntimeError("FluidNC informa que no se ha detectado contacto")
                except queue.Empty:
                    pass
            if ack and (not expect_probe or report is not None):
                return report
        raise TimeoutError("Tiempo agotado esperando respuesta de FluidNC" + (" y [PRB]" if expect_probe else ""))

    def _esperar_posicion_z_palpado(self, z_objetivo, timeout=60.0, tolerancia=0.05):
        """Espera confirmación fresca de FluidNC: Idle y WPos Z en el objetivo."""
        deadline = time.monotonic() + timeout
        confirmaciones = 0
        ultimo_timestamp = -1.0
        while time.monotonic() < deadline:
            if self.probe_cancel.is_set():
                raise RuntimeError("Palpado cancelado mientras se esperaba la posición final")
            enviado = time.monotonic()
            self.escribir_serie(b"?")
            limite_respuesta = min(deadline, time.monotonic() + 1.5)
            respuesta_nueva = False
            while time.monotonic() < limite_respuesta:
                snapshot = dict(self.last_status_snapshot or {})
                timestamp = float(snapshot.get("timestamp", 0.0) or 0.0)
                if timestamp > enviado and timestamp > ultimo_timestamp:
                    respuesta_nueva = True
                    ultimo_timestamp = timestamp
                    estado = str(snapshot.get("state", ""))
                    wpos = snapshot.get("WPos")
                    if wpos and len(wpos) >= 3:
                        z_actual = float(wpos[2])
                    elif snapshot.get("MPos") and snapshot.get("WCO"):
                        z_actual = float(snapshot["MPos"][2]) - float(snapshot["WCO"][2])
                    else:
                        z_actual = None
                    if estado == "Idle" and z_actual is not None and abs(z_actual - z_objetivo) <= tolerancia:
                        confirmaciones += 1
                        if confirmaciones >= 2:
                            _logger.info(
                                "Posición final Z confirmada: WPos Z=%.4f mm (objetivo %.4f mm)",
                                z_actual, z_objetivo,
                            )
                            return z_actual
                    else:
                        confirmaciones = 0
                    break
                time.sleep(0.02)
            if not respuesta_nueva:
                time.sleep(0.08)
        raise TimeoutError(
            f"FluidNC no confirmó la posición final Z={z_objetivo:.4f} mm en estado Idle"
        )

    def _esperar_posicion_xy_palpado(self, x_objetivo, y_objetivo, timeout=30.0, tolerancia=0.05):
        """Confirma con dos informes frescos que FluidNC está Idle en X/Y objetivo."""
        deadline = time.monotonic() + timeout
        confirmaciones = 0
        ultimo_timestamp = -1.0
        while time.monotonic() < deadline:
            if self.probe_cancel.is_set():
                raise RuntimeError("Palpado cancelado mientras se confirmaba el regreso X/Y")
            enviado = time.monotonic()
            self.escribir_serie(b"?")
            limite = min(deadline, time.monotonic() + 1.5)
            nueva = False
            while time.monotonic() < limite:
                snapshot = dict(self.last_status_snapshot or {})
                timestamp = float(snapshot.get("timestamp", 0.0) or 0.0)
                if timestamp > enviado and timestamp > ultimo_timestamp:
                    nueva = True
                    ultimo_timestamp = timestamp
                    estado = str(snapshot.get("state", ""))
                    wpos = snapshot.get("WPos")
                    if wpos and len(wpos) >= 2:
                        x_actual, y_actual = float(wpos[0]), float(wpos[1])
                    elif snapshot.get("MPos") and snapshot.get("WCO"):
                        x_actual = float(snapshot["MPos"][0]) - float(snapshot["WCO"][0])
                        y_actual = float(snapshot["MPos"][1]) - float(snapshot["WCO"][1])
                    else:
                        x_actual = y_actual = None
                    if (estado == "Idle" and x_actual is not None and y_actual is not None
                            and abs(x_actual - x_objetivo) <= tolerancia
                            and abs(y_actual - y_objetivo) <= tolerancia):
                        confirmaciones += 1
                        if confirmaciones >= 2:
                            _logger.info("Regreso X/Y confirmado: WPos X=%.4f Y=%.4f", x_actual, y_actual)
                            return x_actual, y_actual
                    else:
                        confirmaciones = 0
                    break
                time.sleep(0.02)
            if not nueva:
                time.sleep(0.08)
        raise TimeoutError(
            f"FluidNC no confirmó el regreso a X{x_objetivo:.4f} Y{y_objetivo:.4f} en estado Idle"
        )

    def _trabajador_palpado(self, cfg, points, wco, initial_work_z):
        z_reference_write_started = False
        try:
            _logger.info("Inicio palpado: %s puntos; configuración=%s; WCO=%s; Z inicial WPos=%.4f", len(points), cfg, wco, initial_work_z)
            self._registrar_evento_diagnostico("INICIO_MUESTREO", wco_inicio=wco, z_inicial=initial_work_z)
            self._enviar_y_esperar_palpado("G21 G90 G94", 8)
            # No elevar inicialmente 5 mm: el primer punto se palpa desde la
            # altura actual. La retirada corta entre puntos y la final siguen
            # usando sus parámetros independientes.
            last_contact_work_z = None
            plate_reference_work_z = None
            for numero_punto, (x, y) in enumerate(points, start=1):
                if self.probe_cancel.is_set():
                    raise RuntimeError("Palpado cancelado por el usuario")
                while self.probe_paused and not self.probe_cancel.is_set():
                    time.sleep(0.05)
                self._registrar_evento_diagnostico("ANTES_MOVIMIENTO_XY", numero_punto, wco_inicio=wco, z_inicial=initial_work_z)
                self._enviar_y_esperar_palpado(f"G1 X{x:.4f} Y{y:.4f} F{cfg['xyFeed']:.3f}", 60)
                self._registrar_evento_diagnostico("DESPUES_MOVIMIENTO_XY", numero_punto, wco_inicio=wco, z_inicial=initial_work_z)
                _logger.info("Iniciando punto X=%.4f Y=%.4f", x, y)
                report = self._enviar_y_esperar_palpado(
                    f"G91 G38.2 Z-{cfg['depth']:.4f} F{cfg['feed']:.3f}", 90, True)
                _logger.info("Contacto recibido en punto X=%.4f Y=%.4f: %s", x, y, report)
                self._registrar_evento_diagnostico("CONTACTO_SONDA_PRB", numero_punto, prb=report, wco_inicio=wco, z_inicial=initial_work_z)
                if numero_punto == 1:
                    with self.probe_state_lock:
                        self.primer_muestreo_records.append(self._fila_primer_muestreo(
                            "PRIMER_CONTACTO_PRB", self.last_status_snapshot,
                            respuesta=report.get("raw", ""), prb=report,
                            z_inicial=initial_work_z,
                            nota="Respuesta [PRB] original: coordenadas de máquina del contacto exacto."
                        ))
                    snapshot_post_prb = self._consultar_estado_fresco_primer_contacto()
                    with self.probe_state_lock:
                        self.primer_muestreo_records.append(self._fila_primer_muestreo(
                            "ESTADO_INMEDIATO_TRAS_PRIMER_CONTACTO", snapshot_post_prb,
                            respuesta=snapshot_post_prb.get("raw_line", ""),
                            prb=report, z_inicial=initial_work_z,
                            nota="Respuesta original al '?' enviado inmediatamente después del primer PRB."
                        ))
                # G38.2 trabaja en incremental para que el valor sea un recorrido
                # desde la posición actual, no una coordenada Z absoluta.
                self._enviar_y_esperar_palpado("G90", 8)
                # PRB se recibe en coordenadas de máquina; convertir a coordenada
                # Z de trabajo y usar el primer contacto como cero de la placa.
                contact_work_z = report["z"] - wco[2]
                last_contact_work_z = contact_work_z
                with self.probe_state_lock:
                    previous_results = list(self.probe_state_data.get("results", []))
                    if not previous_results:
                        # Referencia física independiente de WCO: PRB entrega MPos.
                        self.probe_state_data["first_contact_mpos_z"] = float(report["z"])
                if not previous_results:
                    reference_z = contact_work_z
                    plate_reference_work_z = contact_work_z
                else:
                    reference_z = float(self.probe_state_data.get("reference_z", contact_work_z))
                result = {"x": x, "y": y, "z": contact_work_z - reference_z,
                          "contact_z": contact_work_z,
                          "machine_x": report["x"], "machine_y": report["y"], "machine_z": report["z"],
                          "mpos_z_antes_retirada": float(report["z"])}
                with self.probe_state_lock:
                    if not previous_results:
                        self.probe_state_data["reference_z"] = contact_work_z
                    self.probe_state_data["results"].append(result)
                    self.probe_state_data["done"] += 1
                    self.probe_state_data["message"] = f"Punto {self.probe_state_data['done']} de {len(points)} completado"
                # Entre puntos se retira para viajar en XY. En el ÚLTIMO punto
                # no retiramos: la corrección final se calcula desde su contacto.
                if numero_punto < len(points):
                    self._enviar_y_esperar_palpado(f"G91 G0 Z{cfg['betweenProbeZ']:.4f}", 45)
                    self._enviar_y_esperar_palpado("G90", 8)
                    # Lectura fresca tras la retirada: no reutilizar el estado anterior al movimiento.
                    snapshot_retirada = self._esperar_retirada_automatica(numero_punto)
                    wpos_retirada = snapshot_retirada.get("WPos") or []
                    mpos_retirada = snapshot_retirada.get("MPos") or []
                    if len(wpos_retirada) < 3 or len(mpos_retirada) < 3:
                        raise RuntimeError(f"P{numero_punto}: FluidNC indicó Idle, pero faltan coordenadas Z válidas")
                    result["z_retirada_trabajo"] = float(wpos_retirada[2])
                    result["z_retirada_maquina"] = float(mpos_retirada[2])
                    result["mpos_z_despues_retirada"] = float(mpos_retirada[2])
                    result["mpos_z_diferencia_retirada"] = (
                        float(mpos_retirada[2]) - float(result["mpos_z_antes_retirada"])
                    )
                    result["estado_retirada"] = "Idle"
                    result["momento_retirada"] = "ENTRE_PUNTOS"
                    self._registrar_evento_diagnostico("DESPUES_RETIRADA_IDLE", numero_punto, wco_inicio=wco, z_inicial=initial_work_z)
                    with self.probe_state_lock:
                        self.primer_muestreo_records.append(self._fila_primer_muestreo(
                            f"DESPUES_RETIRADA_P{numero_punto}", snapshot_retirada,
                            respuesta=snapshot_retirada.get("raw_line", ""),
                            z_inicial=initial_work_z,
                            nota=f"Lectura Z real después de retirada entre puntos P{numero_punto}; estado Idle confirmado antes del siguiente movimiento XY."
                        ))
            # Nueva secuencia final: partir del ÚLTIMO contacto, volver al cero
            # matemático del primer contacto y después subir la retirada segura.
            # No se utiliza la altura inicial de búsqueda ni un destino WPos absoluto.
            if last_contact_work_z is None or plate_reference_work_z is None:
                raise RuntimeError("No hay referencia matemática para la Z final")
            ultimo_relativo = last_contact_work_z - plate_reference_work_z
            correccion_a_cero = -ultimo_relativo
            self._registrar_evento_diagnostico(
                "ANTES_CORRECCION_ULTIMO_CONTACTO", wco_inicio=wco, z_inicial=initial_work_z
            )
            _logger.info(
                "Retirada final desde último contacto: Z relativa=%.4f mm; corrección a cero=%.4f mm; subida=%.4f mm",
                ultimo_relativo, correccion_a_cero, cfg["betweenProbeZ"],
            )
            # Para el caso observado (último contacto negativo), la corrección
            # es una subida. Si exigiera bajar hacia la placa, abortamos por seguridad.
            tolerancia_correccion_z = 0.50  # mm: margen ampliado para pequeños desniveles/variaciones de referencia
            # V2.99 DIAGNOSTICO: registrar claramente si se activa la condición
            # candidata; no cambia el movimiento ni el criterio de seguridad.
            _logger.warning(
                "DIAGNOSTICO V2.99 FINAL Z: ultimo_relativo=%.6f mm; correccion_a_cero=%.6f mm; "
                "retirada_cfg=%.6f mm; tolerancia=%.6f mm; WiFi=%s",
                ultimo_relativo, correccion_a_cero, cfg['betweenProbeZ'],
                tolerancia_correccion_z, getattr(self, 'wifi_mode', 'no_disponible')
            )
            self._registrar_evento_diagnostico(
                "DIAGNOSTICO_CONDICION_CORRECCION_Z", wco_inicio=wco, z_inicial=initial_work_z,
                nota=(f"ultimo_relativo={ultimo_relativo:.6f}; correccion={correccion_a_cero:.6f}; "
                      f"retirada={cfg['betweenProbeZ']:.6f}; tolerancia={tolerancia_correccion_z:.6f}")
            )
            if correccion_a_cero < -tolerancia_correccion_z:
                _logger.error(
                    "DIAGNOSTICO V2.99: CONDICION ACTIVADA; se aborta antes de la retirada final. "
                    "No se emite movimiento Z adicional desde esta rama."
                )
                raise RuntimeError(
                    f"El último contacto está por encima del cero de referencia ({ultimo_relativo:+.3f} mm). "
                    "Se cancela la corrección automática para evitar bajar la fresa hacia la PCB."
                )
            if abs(correccion_a_cero) > tolerancia_correccion_z:
                self._enviar_y_esperar_palpado(f"G91 G0 Z{correccion_a_cero:.4f}", 45)
            self._enviar_y_esperar_palpado("G91 G0 Z" + f"{cfg['betweenProbeZ']:.4f}", 45)
            self._enviar_y_esperar_palpado("G90", 8)
            z_final_segura = plate_reference_work_z + cfg["betweenProbeZ"]
            self._registrar_evento_diagnostico(
                "DESPUES_CERO_MAS_SUBIDA_2MM", wco_inicio=wco, z_inicial=initial_work_z
            )
            # P6: la retirada final no tiene desplazamiento XY posterior entre puntos.
            snapshot_retirada_p6 = self._esperar_retirada_automatica(6)
            wpos_p6 = snapshot_retirada_p6.get("WPos") or []
            mpos_p6 = snapshot_retirada_p6.get("MPos") or []
            if len(wpos_p6) < 3 or len(mpos_p6) < 3:
                raise RuntimeError("P6: FluidNC indicó Idle, pero faltan coordenadas Z válidas")
            with self.probe_state_lock:
                if self.probe_state_data.get("results"):
                    self.probe_state_data["results"][-1]["z_retirada_trabajo"] = float(wpos_p6[2])
                    self.probe_state_data["results"][-1]["z_retirada_maquina"] = float(mpos_p6[2])
                    self.probe_state_data["results"][-1]["mpos_z_antes_retirada"] = float(
                        self.probe_state_data["results"][-1]["machine_z"]
                    )
                    self.probe_state_data["results"][-1]["mpos_z_despues_retirada"] = float(mpos_p6[2])
                    self.probe_state_data["results"][-1]["mpos_z_diferencia_retirada"] = (
                        float(mpos_p6[2]) -
                        float(self.probe_state_data["results"][-1]["machine_z"])
                    )
                    self.probe_state_data["results"][-1]["estado_retirada"] = "Idle"
                    self.probe_state_data["results"][-1]["momento_retirada"] = "RETIRADA_FINAL_P6"
                self.primer_muestreo_records.append(self._fila_primer_muestreo(
                    "Z_DESPUES_RETIRADA_FINAL_P6", snapshot_retirada_p6,
                    respuesta=snapshot_retirada_p6.get("raw_line", ""),
                    z_inicial=initial_work_z,
                    nota="Lectura Z real después de la corrección a cero y retirada final de P6; estado Idle confirmado antes del regreso XY."
                ))
            self._registrar_evento_diagnostico("Z_DESPUES_RETIRADA_FINAL_P6_IDLE", 6, wco_inicio=wco, z_inicial=initial_work_z)
            self._enviar_y_esperar_palpado(
                f"G90 G1 X{cfg['originX']:.4f} Y{cfg['originY']:.4f} F{cfg['xyFeed']:.3f}", 90)
            # V2.40: se elimina la comprobación exacta de WPos Z que detenía
            # el proceso aunque FluidNC ya hubiera aceptado los movimientos.
            # Se conserva la confirmación de regreso X/Y en estado Idle.
            z_final_ordenada = z_final_segura
            self._esperar_posicion_xy_palpado(cfg["originX"], cfg["originY"], timeout=30.0)

            # V2.56: calcular la retirada física REAL antes de escribir WPos Z.
            # Se compara MPos Z del primer contacto PRB de P1 con MPos Z final,
            # después de completar la retirada y regresar al origen XY.
            # Ese delta medido (p. ej. +1.888 mm) pasa a ser la nueva WPos Z.
            # No se usa una constante de +2.000 mm ni la retirada intermedia P6.
            snapshot_final = dict(self.last_status_snapshot or {})
            mpos_final = snapshot_final.get("MPos")
            if not mpos_final or len(mpos_final) < 3:
                raise RuntimeError("No hay MPos final válida para calcular la retirada real de Z")
            mpos_final_z = float(mpos_final[2])
            with self.probe_state_lock:
                self.probe_state_data["mpos_z_regreso_origen"] = mpos_final_z
                mpos_primera_z = self.probe_state_data.get("first_contact_mpos_z")
            if mpos_primera_z is None:
                raise RuntimeError("No se guardó la MPos Z del primer contacto P1")
            diferencia_mpos_z = mpos_final_z - float(mpos_primera_z)
            # Desde este punto cualquier fallo de cálculo/escritura debe
            # reflejarse en rojo en la coordenada WPos Z del panel principal.
            z_reference_write_started = True
            if not (diferencia_mpos_z > 0.0):
                raise RuntimeError(
                    f"La retirada real calculada no es positiva ({diferencia_mpos_z:+.4f} mm); "
                    "no se modifica el cero de trabajo Z."
                )
            with self.probe_state_lock:
                self.probe_state_data["final_mpos_z"] = mpos_final_z
                self.probe_state_data["mpos_z_delta"] = diferencia_mpos_z

            # V2.60: la referencia Z se aplicará más tarde, cuando hayan
            # terminado el guardado y la generación/transferencia del G-code.
            # Aquí solo conservamos el resultado medido para usarlo al final.
            with self.probe_state_lock:
                self.probe_state_data["z_reference_status"] = "pending"
                self.probe_state_data["z_reference_value"] = abs(float(diferencia_mpos_z))
            self._registrar_evento_diagnostico(
                "REFERENCIA_Z_DIFERIDA",
                wco_inicio=wco,
                z_inicial=initial_work_z,
                nota="Asignación Z aplazada hasta finalizar guardado y generación del G-code"
            )
            _logger.info(
                "COMPARACIÓN RETIRADA Z POR MPos: primer contacto=%.4f, final=%.4f, diferencia=%.4f mm; objetivo=%.4f mm",
                float(mpos_primera_z), mpos_final_z, diferencia_mpos_z, abs(diferencia_mpos_z),
            )
            self._registrar_evento_diagnostico(
                "FINAL_MUESTREO_XY_CONFIRMADA_Z_SIN_VERIFICAR", wco_inicio=wco,
                z_inicial=initial_work_z,
            )
            with self.probe_state_lock:
                # V2.38: token único de finalización recibido por señal Qt para guardar los registros reales
                # desde la ventana de muestreo hasta la ventana principal.
                _logger.info(
                    "Palpado completado: WPos Z final=%.3f mm; MPos Z primer contacto=%.3f, "
                    "final=%.3f, diferencia=%.3f mm; regreso X/Y completado",
                    z_final_ordenada, float(mpos_primera_z), mpos_final_z, diferencia_mpos_z,
                )
                self.probe_state_data["message"] = "FIN_MUESTREO_OK"
                # Marca inequívoca de éxito: solo se activa después del regreso XY confirmado.
                self.probe_state_data["completed_successfully"] = True
        except Exception as exc:
            _logger.exception("Error dentro del trabajador de palpado")
            with self.probe_state_lock:
                self.probe_state_data["completed_successfully"] = False
                if z_reference_write_started:
                    self.probe_state_data["z_reference_status"] = "error"
                self.probe_state_data["message"] = "DETENIDO: " + str(exc)
        finally:
            _logger.info("Fin del trabajador de palpado")
            with self.probe_state_lock:
                self.probe_state_data["running"] = False
            self.probe_active = False
            self.probe_paused = False
            # Entregar una copia inmutable del estado final junto con la señal.
            # La GUI no tiene que volver a consultar una variable compartida ni
            # puede leer un estado intermedio: recibe exactamente el mensaje que
            # también se muestra en pantalla (incluido "Palpado terminado").
            with self.probe_state_lock:
                estado_final = {
                    **self.probe_state_data,
                    "results": [dict(item) for item in self.probe_state_data.get("results", [])],
                }
            self.palpado_finalizado.emit(estado_final)

    def pausar_palpado(self):
        if not self.probe_active or self.probe_paused:
            return
        self.probe_paused = True
        try:
            if self.serial_port and self.serial_port.is_open:
                self.escribir_serie(b"!"); self.serial_port.flush()
        except Exception as exc:
            self.probe_state_data["message"] = "Error al pausar: " + str(exc)

    def reanudar_palpado(self):
        if not self.probe_active or not self.probe_paused:
            return
        try:
            if self.serial_port and self.serial_port.is_open:
                self.escribir_serie(b"~"); self.serial_port.flush()
            self.probe_paused = False
        except Exception as exc:
            self.probe_state_data["message"] = "Error al reanudar: " + str(exc)

    def detener_palpado(self):
        if not self.probe_active:
            return
        self.probe_cancel.set()
        self.probe_paused = False
        try:
            if self.serial_port and self.serial_port.is_open:
                self.escribir_serie(b"!"); self.serial_port.flush()
        except Exception as exc:
            self.probe_state_data["message"] = "Error al detener: " + str(exc)

    def aviso_subida_sd(self):
        QMessageBox.information(self.sd_dialog, "AÑADIR ARCHIVOS", "La HMI V182 copia archivos mediante HTTP (/upload) por Wi-Fi. Esta versión de LEKN CNC está conectada por USB serie y FluidNC no ofrece la misma carga de archivos mediante los comandos $SD/List y $SD/Show. Primero dejamos funcionando la lectura; después añadiremos la transferencia por el método compatible.")

    def closeEvent(self, event):
        if self.probe_active:
            self.detener_palpado()
            if self.probe_worker is not None:
                self.probe_worker.join(timeout=1.0)
        self.conexion_pendiente = False
        if self.trabajador_conexion is not None and self.trabajador_conexion.isRunning():
            self.trabajador_conexion.wait(500)
        self.timer_conexion.stop()
        self.conexion_pendiente = False
        self.timer_estado.stop()
        self.timer_serie.stop()
        self.timer_supervision.stop()
        self.timer_guardar.stop()
        self.timer_lectura.stop()
        self.sd_timer.stop()
        self.pc_stream_timer.stop()
        if self.serial_port and self.serial_port.is_open:
            try:
                if self.jog_active or self.continuous_active:
                    self.escribir_serie(b"\x85")
                self.serial_port.close()
            except Exception:
                pass
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Pantalla de bienvenida: se muestra durante 2 segundos y no altera
    # el tamaño ni la geometría de la ventana principal.
    # En desarrollo se leen los recursos junto a main.py; en el EXE,
    # PyInstaller los extrae bajo sys._MEIPASS.
    base_recursos = pathlib.Path(getattr(sys, "_MEIPASS", pathlib.Path(__file__).resolve().parent))
    splash_path = base_recursos / "assets" / "splash_autoleveler_guardada.png"
    splash = None
    if splash_path.is_file():
        pixmap = QPixmap(str(splash_path))
        if not pixmap.isNull():
            pixmap = pixmap.scaled(
                600, 400, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            # Crédito visible y discreto, en la esquina inferior derecha.
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing, True)
            font = QFont("Arial", 11)
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(QColor(190, 235, 205))
            painter.drawText(
                pixmap.rect().adjusted(-18, -18, -18, -18),
                Qt.AlignRight | Qt.AlignBottom,
                "Powered by ChatGPT"
            )
            painter.end()
            splash = QSplashScreen(pixmap, Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
            splash.show()
            app.processEvents()

    ventana = LeknCNC()

    def mostrar_ventana_principal():
        ventana.showMaximized()
        if splash is not None:
            splash.finish(ventana)

    if splash is not None:
        QTimer.singleShot(2000, mostrar_ventana_principal)
    else:
        mostrar_ventana_principal()

    sys.exit(app.exec())
