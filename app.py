import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import os
from decimal import Decimal, InvalidOperation

from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Date,
    Float,
    Enum,
)
from sqlalchemy.orm import declarative_base, sessionmaker
import enum

# ----------------------------
#Configuración de la BD
# ----------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "hotel.db")
ENGINE = create_engine(f"sqlite:///{DB_PATH}", echo=False, future=True)
Session = sessionmaker(bind=ENGINE)
Base = declarative_base()


class TipoPagoEnum(enum.Enum):
    efectivo = "Efectivo"
    debito = "Debito"
    credito = "Credito"
    transferencia = "Transferencia"
    dolar = "Dolar"


class TipoHabitacionEnum(enum.Enum):
    individual = "Individual"
    doble = "Doble"
    departamento = "Departamento"


class Cliente(Base):
    __tablename__ = "clientes"
    id = Column(Integer, primary_key=True)
    nombre = Column(String, nullable=False)
    rut = Column(String, nullable=False)
    telefono = Column(String, nullable=True)
    procedencia = Column(String, nullable=True)
    monto = Column(Float, nullable=True)
    tipo_pago = Column(String, nullable=False)
    fecha_llegada = Column(Date, nullable=False)
    fecha_salida = Column(Date, nullable=False)
    habitacion = Column(Integer, nullable=False)
    tipo_habitacion = Column(String, nullable=False)
    anio = Column(Integer, nullable=False)
    mes = Column(Integer, nullable=False)


def crear_bd():
    Base.metadata.create_all(ENGINE)
# ----------------------------
#Utilidadesssss
# ----------------------------

def parse_fecha(text):
    for fmt in ("%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError("Formato de fecha inválido. Usa DD-MM-AAAA o DD/MM/AAAA")
def validar_habitacion(n):
    try:
        v = int(n)
    except ValueError:
        raise ValueError("Número de habitación inválido")
    if v < 1 or v > 29:
        raise ValueError("La habitación debe estar entre 1 y 29")
    return v
# ----------------------------
#Lógica de datos :D
# ----------------------------

def agregar_cliente_db(datos):
    session = Session()
    try:
        cliente = Cliente(
            nombre=datos["nombre"],
            rut=datos["rut"],
            telefono=datos.get("telefono", ""),
            procedencia=datos.get("procedencia", ""),
            monto=float(datos["monto"]),
            tipo_pago=datos["tipo_pago"],
            fecha_llegada=datos["fecha_llegada"],
            fecha_salida=datos["fecha_salida"],
            habitacion=datos["habitacion"],
            tipo_habitacion=datos["tipo_habitacion"],
            anio=datos["fecha_llegada"].year,
            mes=datos["fecha_llegada"].month,
        )
        session.add(cliente)
        session.commit()
        return cliente.id
    except Exception as e:
        session.rollback()
        raise
    finally:
        session.close()


def obtener_clientes(mes=None, anio=None):
    session = Session()
    try:
        q = session.query(Cliente)
        if mes is not None:
            q = q.filter(Cliente.mes == mes)
        if anio is not None:
            q = q.filter(Cliente.anio == anio)
        return q.order_by(Cliente.fecha_llegada.desc()).all()
    finally:
        session.close()


def calcular_reporte(mes, anio):
    session = Session()
    try:
        q = session.query(Cliente).filter(Cliente.mes == mes, Cliente.anio == anio).all()
        total = 0.0
        por_tipo = {t.value: 0.0 for t in TipoPagoEnum}
        for c in q:
            total += float(c.monto)
            por_tipo[c.tipo_pago] = por_tipo.get(c.tipo_pago, 0.0) + float(c.monto)
        return {"total": total, "por_tipo": por_tipo, "registros": q}
    finally:
        session.close()




# ---------------------------------------------------------------------------------------------------------------
#Tkinter
# ---------------------------------------------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Hotel Gran Luna")
        self.geometry("900x600")

        frm = ttk.Frame(self, padding=10)
        frm.pack(fill=tk.BOTH, expand=True)

        lbl = ttk.Label(frm, text="Hotel Gran Luna", font=(None, 18))
        lbl.pack(pady=6)

        #Botones princpales
        btn_frame = ttk.Frame(frm)
        btn_frame.pack(fill=tk.X, pady=6)

        ttk.Button(btn_frame, text="Agregar cliente", command=self.abrir_form).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Ver clientes", command=self.abrir_lista).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Reporte mensual", command=self.abrir_reporte).pack(side=tk.LEFT, padx=4)

        #Vista rápida con filtros
        filt_frame = ttk.Labelframe(frm, text="Filtros rápidos")
        filt_frame.pack(fill=tk.X, pady=8)

        ttk.Label(filt_frame, text="Mes (1-12):").pack(side=tk.LEFT, padx=4)
        self.ent_mes = ttk.Entry(filt_frame, width=6)
        self.ent_mes.pack(side=tk.LEFT)
        ttk.Label(filt_frame, text="Año:").pack(side=tk.LEFT, padx=4)
        self.ent_anio = ttk.Entry(filt_frame, width=8)
        self.ent_anio.pack(side=tk.LEFT)
        ttk.Button(filt_frame, text="Aplicar", command=self.actualizar_vista).pack(side=tk.LEFT, padx=6)

        #Treeview principal
        anchos = {
    "Nombre": 120,
    "Rut": 100,
    "Telefono": 100,
    "Procedencia": 120,
    "Monto": 80,
    "Llegada": 100,
    "Salida": 100,
    "Habitacion": 80,
    }
        cols = ("Nombre", "Rut", "Telefono", "Procedencia", "Monto", "Llegada", "Salida", "Habitacion")
        self.tree = ttk.Treeview(frm, columns=cols, show="headings", height=18)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, anchor=tk.CENTER, width=anchos[c])
        self.tree.pack(fill=tk.BOTH, expand=True)

        self.actualizar_vista()

    def actualizar_vista(self):
        mes = self.ent_mes.get().strip()
        anio = self.ent_anio.get().strip()
        mes_val = int(mes) if mes.isdigit() else None
        anio_val = int(anio) if anio.isdigit() else None
        registros = obtener_clientes(mes_val, anio_val)

        #limpiar tree
        for i in self.tree.get_children():
            self.tree.delete(i)
        for c in registros:
            self.tree.insert("", tk.END, values=(
                c.nombre, c.rut, c.telefono, c.procedencia, f"{c.monto:.2f}",
                c.fecha_llegada.strftime("%d-%m-%Y"), c.fecha_salida.strftime("%d-%m-%Y"), c.habitacion
            ))

    def abrir_form(self):
        FormAgregar(self, on_guardar=self.actualizar_vista)
 
    def abrir_lista(self):
        ListaClientes(self)
    def abrir_reporte(self):
        VentanaReporte(self)


class FormAgregar(tk.Toplevel):
    def __init__(self, parent, on_guardar=None):
        super().__init__(parent)
        self.title("Agregar cliente")
        self.on_guardar = on_guardar

        frm = ttk.Frame(self, padding=10)
        frm.pack(fill=tk.BOTH, expand=True)
        #Campos
        labels = [
            ("Nombre", "nombre"), ("RUT", "rut"), ("Teléfono", "telefono"), ("Procedencia", "procedencia"),
            ("Monto", "monto"), ("Tipo de pago", "tipo_pago"), ("Fecha llegada", "fecha_llegada"), ("Fecha salida", "fecha_salida"),
            ("Habitación (1-29)", "habitacion"), ("Tipo habitación", "tipo_habitacion"),
        ]
        self.vars = {}
        for i, (lab, key) in enumerate(labels):
            ttk.Label(frm, text=lab).grid(row=i, column=0, sticky=tk.W, pady=4)
            if key == "tipo_pago":
                cb = ttk.Combobox(frm, values=[t.value for t in TipoPagoEnum], state="readonly")
                cb.grid(row=i, column=1, sticky=tk.EW)
                cb.current(0)
                self.vars[key] = cb
            elif key == "tipo_habitacion":
                cb = ttk.Combobox(frm, values=[t.value for t in TipoHabitacionEnum], state="readonly")
                cb.grid(row=i, column=1, sticky=tk.EW)
                cb.current(0)
                self.vars[key] = cb
            else:
                ent = ttk.Entry(frm)
                ent.grid(row=i, column=1, sticky=tk.EW)
                self.vars[key] = ent

        frm.columnconfigure(1, weight=1)
        btn = ttk.Button(frm, text="Guardar", command=self.guardar)
        btn.grid(row=len(labels), column=0, columnspan=2, pady=8)

    def guardar(self):
        try:
            nombre = self.vars["nombre"].get().strip()
            rut = self.vars["rut"].get().strip()
            telefono = self.vars["telefono"].get().strip()
            procedencia = self.vars["procedencia"].get().strip()
            monto_text = self.vars["monto"].get().strip()
            if not monto_text:
                raise ValueError("Ingrese un monto")
            try:
                monto = float(Decimal(monto_text))
            except (InvalidOperation, ValueError):
                raise ValueError("Monto inválido")
            tipo_pago = self.vars["tipo_pago"].get()
            fecha_llegada = parse_fecha(self.vars["fecha_llegada"].get().strip())
            fecha_salida = parse_fecha(self.vars["fecha_salida"].get().strip())
            habitacion = validar_habitacion(self.vars["habitacion"].get().strip())
            tipo_hab = self.vars["tipo_habitacion"].get()

            if not nombre or not rut:
                raise ValueError("Nombre y RUT son obligatorios")

            datos = {
                "nombre": nombre,
                "rut": rut,
                "telefono": telefono,
                "procedencia": procedencia,
                "monto": monto,
                "tipo_pago": tipo_pago,
                "fecha_llegada": fecha_llegada,
                "fecha_salida": fecha_salida,
                "habitacion": habitacion,
                "tipo_habitacion": tipo_hab,
            }
            agregar_cliente_db(datos)
            messagebox.showinfo("OK", "Cliente guardado correctamente")
            if self.on_guardar:
                self.on_guardar()
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class ListaClientes(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Lista de clientes")
        self.geometry("1000x500")
        frm = ttk.Frame(self, padding=10)
        frm.pack(fill=tk.BOTH, expand=True)

        #Controles para filtrar
        control = ttk.Frame(frm)
        control.pack(fill=tk.X)

        ttk.Label(control, text="Mes:").pack(side=tk.LEFT, padx=4)
        self.mes_ent = ttk.Entry(control, width=6)
        self.mes_ent.pack(side=tk.LEFT)
        ttk.Label(control, text="Año:").pack(side=tk.LEFT, padx=4)
        self.anio_ent = ttk.Entry(control, width=8)
        self.anio_ent.pack(side=tk.LEFT)
        ttk.Button(control, text="Filtrar", command=self.cargar).pack(side=tk.LEFT, padx=6)

        cols = ("id", "nombre", "rut", "telefono", "procedencia", "monto", "tipo_pago", "llegada", "salida", "habitacion", "tipo_hab")
        self.tree = ttk.Treeview(frm, columns=cols, show="headings", height=18)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, anchor=tk.CENTER)
        self.tree.pack(fill=tk.BOTH, expand=True)

        self.cargar()

    def cargar(self):
        mes = self.mes_ent.get().strip()
        anio = self.anio_ent.get().strip()
        mes_val = int(mes) if mes.isdigit() else None
        anio_val = int(anio) if anio.isdigit() else None
        regs = obtener_clientes(mes_val, anio_val)
        for i in self.tree.get_children():
            self.tree.delete(i)
        for c in regs:
            self.tree.insert("", tk.END, values=(
                c.id, c.nombre, c.rut, c.telefono, c.procedencia, f"{c.monto:.2f}", c.tipo_pago,
                c.fecha_llegada.strftime("%Y-%m-%d"), c.fecha_salida.strftime("%Y-%m-%d"), c.habitacion, c.tipo_habitacion
            ))

# ------------------------------ Ventana de reporte ------------------------------
class VentanaReporte(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Reporte mensual")
        frm = ttk.Frame(self, padding=10)
        frm.pack(fill=tk.BOTH, expand=True)

        control = ttk.Frame(frm)
        control.pack(fill=tk.X, pady=6)
        ttk.Label(control, text="Mes (1-12):").pack(side=tk.LEFT, padx=4)
        self.mes_ent = ttk.Entry(control, width=6)
        self.mes_ent.pack(side=tk.LEFT)
        ttk.Label(control, text="Año:").pack(side=tk.LEFT, padx=4)
        self.anio_ent = ttk.Entry(control, width=8)
        self.anio_ent.pack(side=tk.LEFT)
        ttk.Button(control, text="Generar", command=self.generar).pack(side=tk.LEFT, padx=6)

        #Resultado
        self.lbl_total = ttk.Label(frm, text="Total: 0.00", font=(None, 14))
        self.lbl_total.pack(pady=6)

        columns = ("tipo_pago", "monto")
        self.tv = ttk.Treeview(frm, columns=columns, show="headings")
        for c in columns:
            self.tv.heading(c, text=c)
            self.tv.column(c, anchor=tk.CENTER)
        self.tv.pack(fill=tk.BOTH, expand=True)

    def generar(self):
        mes = self.mes_ent.get().strip()
        anio = self.anio_ent.get().strip()
        if not mes.isdigit() or not anio.isdigit():
            messagebox.showerror("Error", "Mes y año deben ser numéricos")
            return
        mes_val = int(mes)
        anio_val = int(anio)
        rep = calcular_reporte(mes_val, anio_val)
        total = rep["total"]
        self.lbl_total.config(text=f"Total: {total:.2f}")
        for i in self.tv.get_children():
            self.tv.delete(i)
        for tipo, monto in rep["por_tipo"].items():
            self.tv.insert("", tk.END, values=(tipo, f"{monto:.2f}"))
# ---------------------------------------------------------------------------------------------------------------
#Punto de entrada
# ---------------------------------------------------------------------------------------------------------------
if __name__ == "__main__":
    crear_bd()
    app = App()
    app.mainloop()
