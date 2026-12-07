from flask import Flask, render_template, redirect, url_for, request, session
import sqlite3
import json
import os
import uuid
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "clave_secreta_proyecto"


# ==========================================
# CONEXIÓN A LA BASE DE DATOS
# ==========================================

def conectar():
    conexion = sqlite3.connect("basedatos.db")
    return conexion


# ==========================================
# CREAR Y ACTUALIZAR BASE DE DATOS
# ==========================================

def crear_base():

    conexion = conectar()
    cursor = conexion.cursor()

    # TABLA DE USUARIOS
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            correo TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    # AGREGAR INDICADOR DE OPINIONES
    cursor.execute("PRAGMA table_info(usuarios)")
    columnas_usuarios = [
        columna[1] for columna in cursor.fetchall()
    ]

    if "opinion_completada" not in columnas_usuarios:
        cursor.execute("""
            ALTER TABLE usuarios
            ADD COLUMN opinion_completada INTEGER DEFAULT 0
        """)

    # TABLA DE DATOS DEL USUARIO
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS datos_usuario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_usuario INTEGER NOT NULL,
            meta TEXT,
            peso TEXT,
            estatura TEXT,
            edad TEXT,
            ya_paso INTEGER DEFAULT 0,
            FOREIGN KEY(id_usuario) REFERENCES usuarios(id)
        )
    """)

    # COMPROBAR COLUMNAS DE DATOS DEL USUARIO
    cursor.execute("PRAGMA table_info(datos_usuario)")
    columnas = [
        columna[1] for columna in cursor.fetchall()
    ]

    if "deportes" not in columnas:
        cursor.execute("""
            ALTER TABLE datos_usuario
            ADD COLUMN deportes TEXT
        """)

    if "horarios" not in columnas:
        cursor.execute("""
            ALTER TABLE datos_usuario
            ADD COLUMN horarios TEXT
        """)

    if "foto" not in columnas:
        cursor.execute("""
            ALTER TABLE datos_usuario
            ADD COLUMN foto TEXT
        """)

    if "notificaciones" not in columnas:
        cursor.execute("""
            ALTER TABLE datos_usuario
            ADD COLUMN notificaciones INTEGER DEFAULT 0
        """)

    conexion.commit()
    conexion.close()


# CREAR BASE DE DATOS AL INICIAR
crear_base()


# ==========================================
# CONSULTAR DATOS DEL USUARIO
# ==========================================

def obtener_datos(id_user):

    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute("""
        SELECT meta, peso, estatura, edad
        FROM datos_usuario
        WHERE id_usuario = ?
    """, (id_user,))

    datos = cursor.fetchone()

    conexion.close()

    return datos or (None, None, None, None)


# ==========================================
# PÁGINA PRINCIPAL
# ==========================================

@app.route("/")
def bienvenido():
    return render_template("bienvenido.html")


@app.route("/index")
def index():
    return render_template("index.html")


@app.route("/inicio")
def inicio():
    return render_template("index.html")


# ==========================================
# INICIAR SESIÓN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        correo = request.form.get("correo")
        password = request.form.get("password")

        conexion = conectar()
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT * FROM usuarios
            WHERE correo = ? AND password = ?
        """, (correo, password))

        usuario = cursor.fetchone()

        if usuario:

            session["id_usuario"] = usuario[0]
            session["nombre_usuario"] = usuario[1]

            cursor.execute("""
                SELECT ya_paso
                FROM datos_usuario
                WHERE id_usuario = ?
            """, (usuario[0],))

            datos = cursor.fetchone()

            conexion.close()

            if datos and datos[0] == 1:
                return redirect(url_for("cambia_datos"))

            return redirect(url_for("bienvenida_usuario"))

        conexion.close()

        return render_template(
            "login.html",
            error="Correo o contraseña incorrectos"
        )

    return render_template("login.html")


# ==========================================
# REGISTRO
# ==========================================

@app.route("/registro", methods=["GET", "POST"])
def registro():

    if request.method == "POST":

        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip()
        password = request.form.get("password", "")

        try:

            conexion = conectar()
            cursor = conexion.cursor()

            cursor.execute("""
                INSERT INTO usuarios (nombre, correo, password)
                VALUES (?, ?, ?)
            """, (nombre, correo, password))

            conexion.commit()
            conexion.close()

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:

            return render_template(
                "registro.html",
                error="Ese correo ya está registrado"
            )

    return render_template("registro.html")


# ==========================================
# BIENVENIDA DEL USUARIO
# GUARDAR DATOS INICIALES
# ==========================================

@app.route("/bienvenida_usuario", methods=["GET", "POST"])
def bienvenida_usuario():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    nombre = session["nombre_usuario"]
    id_user = session["id_usuario"]

    if request.method == "POST":

        meta = request.form.get("meta", "").strip()
        peso = request.form.get("peso", "").strip()
        estatura = request.form.get("estatura", "").strip()
        edad = request.form.get("edad", "").strip()

        conexion = conectar()
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT id FROM datos_usuario
            WHERE id_usuario = ?
        """, (id_user,))

        existe = cursor.fetchone()

        if existe:

            cursor.execute("""
                UPDATE datos_usuario
                SET meta = CASE WHEN ? != '' THEN ? ELSE meta END,
                    peso = CASE WHEN ? != '' THEN ? ELSE peso END,
                    estatura = CASE WHEN ? != '' THEN ? ELSE estatura END,
                    edad = CASE WHEN ? != '' THEN ? ELSE edad END,
                    ya_paso = 1
                WHERE id_usuario = ?
            """, (
                meta, meta,
                peso, peso,
                estatura, estatura,
                edad, edad,
                id_user
            ))

        else:

            cursor.execute("""
                INSERT INTO datos_usuario
                (id_usuario, meta, peso, estatura, edad, ya_paso)
                VALUES (?, ?, ?, ?, ?, 1)
            """, (
                id_user,
                meta or None,
                peso or None,
                estatura or None,
                edad or None
            ))

        conexion.commit()
        conexion.close()

        return redirect(url_for("opciones"))

    datos = obtener_datos(id_user)

    return render_template(
        "bienvenida_usuario.html",
        nombre=nombre,
        datos=datos
    )


# ==========================================
# CAMBIAR DATOS PERSONALES
# ==========================================

@app.route("/cambia_datos", methods=["GET", "POST"])
def cambia_datos():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    nombre = session["nombre_usuario"]
    id_user = session["id_usuario"]

    if request.method == "POST":

        meta = request.form.get("meta", "").strip()
        peso = request.form.get("peso", "").strip()
        estatura = request.form.get("estatura", "").strip()
        edad = request.form.get("edad", "").strip()

        conexion = conectar()
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT meta, peso, estatura, edad
            FROM datos_usuario
            WHERE id_usuario = ?
        """, (id_user,))

        anteriores = cursor.fetchone()

        if anteriores:

            meta = meta if meta else anteriores[0]
            peso = peso if peso else anteriores[1]
            estatura = estatura if estatura else anteriores[2]
            edad = edad if edad else anteriores[3]

            cursor.execute("""
                UPDATE datos_usuario
                SET meta = ?,
                    peso = ?,
                    estatura = ?,
                    edad = ?,
                    ya_paso = 1
                WHERE id_usuario = ?
            """, (
                meta,
                peso,
                estatura,
                edad,
                id_user
            ))

        else:

            cursor.execute("""
                INSERT INTO datos_usuario
                (id_usuario, meta, peso, estatura, edad, ya_paso)
                VALUES (?, ?, ?, ?, ?, 1)
            """, (
                id_user,
                meta,
                peso,
                estatura,
                edad
            ))

        conexion.commit()
        conexion.close()

        return redirect(url_for("cambia_datos", menu=1))

    datos = obtener_datos(id_user)

    mostrar_menu = request.args.get("menu") == "1"

    return render_template(
        "cambia_datos.html",
        nombre=nombre,
        datos=datos,
        mostrar_menu=mostrar_menu
    )


# ==========================================
# ACERCA DE
# ==========================================

@app.route("/acerca")
def acerca():
    return render_template("acerca.html")


# ==========================================
# OPCIONES
# ==========================================

@app.route("/opciones")
def opciones():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    return render_template("opciones.html")


# ==========================================
# COMIDA
# ==========================================

@app.route("/comida")
def comida():
    return render_template("comida.html")


# ==========================================
# CATÁLOGO
# ==========================================

@app.route("/catalogo")
def catalogo():
    return render_template("catalogo.html")


# ==========================================
# CALENTAMIENTO
# ==========================================

@app.route("/calentamiento")
def calentamiento():
    return render_template("calentamiento.html")


# ==========================================
# HORARIOS
# ==========================================

@app.route("/horarios")
def horarios():
    return render_template("horarios.html")


# ==========================================
# UBICACIONES
# ==========================================

@app.route("/ubicaciones")
def ubicaciones():
    return render_template("ubicaciones.html")


# ==========================================
# ACTIVIDADES
# ==========================================

@app.route("/actividades")
def actividades():
    return render_template("actividades.html")


# ==========================================
# INFORMACIÓN TEPALCATES
# ==========================================

@app.route("/informacion_tepalcates")
def informacion_tepalcates():
    return render_template("informacion_tepalcates.html")


# ==========================================
# CANCHAS TEPALCATES
# ==========================================

@app.route("/canchas_tepalcates")
def canchas_tepalcates():
    return render_template("canchas_tepalcates.html")


# ==========================================
# ESTADÍSTICAS
# ==========================================

@app.route("/estadisticas")
def estadisticas():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    id_user = session["id_usuario"]
    nombre_usuario = session.get("nombre_usuario", "")

    datos = obtener_datos(id_user)

    meta_usuario = datos[0] or ""
    peso_usuario = datos[1] or ""
    estatura_usuario = datos[2] or ""
    edad_usuario = datos[3] or ""

    return render_template(
        "estadisticas.html",
        nombre_usuario=nombre_usuario,
        datos=datos,
        meta_usuario=meta_usuario,
        peso_usuario=peso_usuario,
        estatura_usuario=estatura_usuario,
        edad_usuario=edad_usuario
    )


# ==========================================
# PERFIL DEL USUARIO
# ==========================================

@app.route("/perfil")
def perfil():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    id_user = session["id_usuario"]

    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute("""
        SELECT nombre
        FROM usuarios
        WHERE id = ?
    """, (id_user,))

    usuario = cursor.fetchone()

    conexion.close()

    datos = obtener_datos(id_user)

    nombre_usuario = usuario[0] if usuario else ""
    meta_usuario = datos[0] or ""

    return render_template(
        "perfil.html",
        nombre_usuario=nombre_usuario,
        meta_usuario=meta_usuario
    )


# ==========================================
# API DEL PERFIL
# RECUPERAR Y GUARDAR DEPORTES Y HORARIOS
# ==========================================

@app.route("/api/perfil", methods=["GET", "POST"])
def api_perfil():

    if "id_usuario" not in session:
        return {"error": "Debes iniciar sesión"}, 401

    id_user = session["id_usuario"]

    conexion = conectar()
    cursor = conexion.cursor()

    if request.method == "GET":

        cursor.execute("""
            SELECT
                usuarios.nombre,
                datos_usuario.meta,
                datos_usuario.deportes,
                datos_usuario.horarios,
                datos_usuario.foto,
                datos_usuario.notificaciones
            FROM usuarios
            LEFT JOIN datos_usuario
                ON usuarios.id = datos_usuario.id_usuario
            WHERE usuarios.id = ?
        """, (id_user,))

        datos = cursor.fetchone()

        conexion.close()

        if not datos:
            return {"error": "No se encontraron los datos"}, 404

        try:
            deportes = json.loads(datos[2]) if datos[2] else []
        except (ValueError, TypeError):
            deportes = []

        try:
            horarios = json.loads(datos[3]) if datos[3] else []
        except (ValueError, TypeError):
            horarios = []

        return {
            "nombre": datos[0] or "",
            "meta": datos[1] or "",
            "deportes": deportes,
            "horarios": horarios,
            "foto": datos[4] or "",
            "notificaciones": bool(datos[5])
        }

    datos = request.get_json(silent=True) or {}

    deportes = datos.get("deportes", [])
    horarios = datos.get("horarios", [])
    notificaciones = 1 if datos.get("notificaciones") else 0

    if not isinstance(deportes, list) or not isinstance(horarios, list):
        conexion.close()
        return {"error": "Los datos enviados no son válidos"}, 400

    if not all(isinstance(d, str) for d in deportes):
        conexion.close()
        return {"error": "La lista de deportes no es válida"}, 400

    if not all(isinstance(h, dict) for h in horarios):
        conexion.close()
        return {"error": "La lista de horarios no es válida"}, 400

    deportes_json = json.dumps(deportes, ensure_ascii=False)
    horarios_json = json.dumps(horarios, ensure_ascii=False)

    cursor.execute("""
        SELECT id
        FROM datos_usuario
        WHERE id_usuario = ?
    """, (id_user,))

    existe = cursor.fetchone()

    if existe:

        cursor.execute("""
            UPDATE datos_usuario
            SET deportes = ?,
                horarios = ?,
                notificaciones = ?
            WHERE id_usuario = ?
        """, (
            deportes_json,
            horarios_json,
            notificaciones,
            id_user
        ))

    else:

        cursor.execute("""
            INSERT INTO datos_usuario
            (
                id_usuario,
                deportes,
                horarios,
                notificaciones,
                ya_paso
            )
            VALUES (?, ?, ?, ?, 1)
        """, (
            id_user,
            deportes_json,
            horarios_json,
            notificaciones
        ))

    conexion.commit()
    conexion.close()

    return {
        "mensaje": "Perfil guardado correctamente"
    }, 200


# ==========================================
# GUARDAR FOTOGRAFÍA DEL PERFIL
# ==========================================

@app.route("/api/perfil/foto", methods=["POST"])
def api_perfil_foto():

    if "id_usuario" not in session:
        return {"error": "Debes iniciar sesión"}, 401

    archivo = request.files.get("foto")

    if not archivo or not archivo.filename:
        return {"error": "No seleccionaste una fotografía"}, 400

    extensiones = {".jpg", ".jpeg", ".png", ".webp"}

    nombre_seguro = secure_filename(archivo.filename)
    extension = os.path.splitext(nombre_seguro)[1].lower()

    if extension not in extensiones:
        return {"error": "Formato de imagen no permitido"}, 400

    carpeta = os.path.join(app.static_folder, "fotos")

    os.makedirs(carpeta, exist_ok=True)

    nombre_archivo = str(uuid.uuid4()) + extension
    ruta = os.path.join(carpeta, nombre_archivo)

    archivo.save(ruta)

    foto_url = url_for(
        "static",
        filename="fotos/" + nombre_archivo
    )

    id_user = session["id_usuario"]

    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute("""
        SELECT id
        FROM datos_usuario
        WHERE id_usuario = ?
    """, (id_user,))

    existe = cursor.fetchone()

    if existe:

        cursor.execute("""
            UPDATE datos_usuario
            SET foto = ?
            WHERE id_usuario = ?
        """, (foto_url, id_user))

    else:

        cursor.execute("""
            INSERT INTO datos_usuario
            (id_usuario, foto, ya_paso)
            VALUES (?, ?, 1)
        """, (id_user, foto_url))

    conexion.commit()
    conexion.close()

    return {
        "mensaje": "Fotografía guardada correctamente",
        "foto": foto_url
    }, 200


# ==========================================
# SALIR DESDE OPCIONES
# MANDAR DIRECTAMENTE A OPINIONES
# ==========================================

@app.route("/salir_opciones")
def salir_opciones():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    return redirect(url_for("opiniones"))


# ==========================================
# OPINIONES
# ENVIAR MANDA A ATENCIÓN
# NO SE GUARDA EL COMENTARIO
# ==========================================

@app.route("/opiniones", methods=["GET", "POST"])
def opiniones():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        # RECIBIR EL COMENTARIO
        # NO SE GUARDA EN LA BASE DE DATOS
        comentario = request.form.get("comentario", "")

        # CERRAR SESIÓN
        session.clear()

        # MOSTRAR PÁGINA DE ATENCIÓN
        return redirect(url_for("atencion"))

    return render_template("opiniones.html")


# ==========================================
# OMITIR OPINIÓN
# MANDAR A ATENCIÓN
# ==========================================

@app.route("/omitir_opinion", methods=["POST"])
def omitir_opinion():

    # CERRAR SESIÓN
    session.clear()

    # MOSTRAR PÁGINA DE ATENCIÓN
    return redirect(url_for("atencion"))


# ==========================================
# PÁGINA DE ATENCIÓN
# ==========================================

@app.route("/atencion")
def atencion():

    return render_template("atencion.html")


# ==========================================
# CERRAR SESIÓN
# ==========================================

@app.route("/salir")
@app.route("/logout")
def salir():

    session.clear()

    return redirect(url_for("atencion"))


# ==========================================
# EJECUTAR APLICACIÓN
# ==========================================

if __name__ == "__main__":
    app.run(debug=True, port=5000)