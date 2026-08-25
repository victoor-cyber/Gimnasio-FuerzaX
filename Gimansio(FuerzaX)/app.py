from flask import Flask, render_template, request, redirect, session, flash
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
import os
import smtplib
import uuid
from werkzeug.utils import secure_filename

from email.message import EmailMessage



app = Flask(__name__)


# ==========================================
# CONFIGURACIÓN SEGURA
# ==========================================

app.secret_key = os.environ.get(
    "FUERZAX_SECRET_KEY",
    "clave-desarrollo-fuerzax"
)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


serializador = URLSafeTimedSerializer(
    app.secret_key
)


CORREO_EMISOR = os.environ.get(
    "FUERZAX_CORREO"
)

PASSWORD_CORREO = os.environ.get(
    "FUERZAX_PASSWORD_CORREO"
)

CARPETA_EJERCICIOS = os.path.join(
    app.root_path,
    "static",
    "img",
    "ejercicios"
)

CARPETA_MAQUINAS = os.path.join(
    app.root_path,
    "static",
    "img",
    "maquinas"
)

CARPETA_PERFILES = os.path.join(
    app.root_path,
    "static",
    "img",
    "perfiles"
)

os.makedirs(CARPETA_EJERCICIOS, exist_ok=True)
os.makedirs(CARPETA_MAQUINAS, exist_ok=True)
os.makedirs(CARPETA_PERFILES, exist_ok=True)

EXTENSIONES_PERMITIDAS = {
    "png",
    "jpg",
    "jpeg",
    "webp"
}



def guardar_imagen_perfil(archivo):

    nombre_seguro = secure_filename(archivo.filename or "")

    if not nombre_seguro or not imagen_permitida(nombre_seguro):
        return None

    extension = nombre_seguro.rsplit(".", 1)[1].lower()

    nombre_archivo = f"{uuid.uuid4().hex}.{extension}"

    archivo.save(
        os.path.join(
            CARPETA_PERFILES,
            nombre_archivo
        )
    )

    return nombre_archivo
def eliminar_imagen_maquina(nombre_archivo):

    if not nombre_archivo:
        return

    ruta = os.path.join(
        CARPETA_MAQUINAS,
        secure_filename(nombre_archivo)
    )

    if os.path.isfile(ruta):
        os.remove(ruta)

def eliminar_imagen_perfil(nombre_archivo):

    if not nombre_archivo:
        return

    nombre_seguro = secure_filename(
        os.path.basename(nombre_archivo)
    )

    if nombre_seguro != nombre_archivo:
        return

    ruta = os.path.join(
        CARPETA_PERFILES,
        nombre_seguro
    )

    if os.path.isfile(ruta):
        os.remove(ruta)

def imagen_permitida(nombre_archivo):

    if not nombre_archivo:
        return False

    if "." not in nombre_archivo:
        return False

    extension = nombre_archivo.rsplit(".", 1)[1].lower()

    return extension in EXTENSIONES_PERMITIDAS


def guardar_imagen_maquina(archivo):

    if not archivo or not archivo.filename:
        return None

    nombre = secure_filename(archivo.filename)

    if not imagen_permitida(nombre):
        return None

    extension = nombre.rsplit(".", 1)[1].lower()

    nuevo_nombre = f"{uuid.uuid4().hex}.{extension}"

    ruta = os.path.join(
        CARPETA_MAQUINAS,
        nuevo_nombre
    )

    archivo.save(ruta)

    return nuevo_nombre

def guardar_imagen_ejercicio(archivo):

    if not archivo or not archivo.filename:
        return None

    nombre = secure_filename(archivo.filename)

    if not imagen_permitida(nombre):
        return None

    extension = nombre.rsplit(".", 1)[1].lower()

    nuevo_nombre = f"{uuid.uuid4().hex}.{extension}"

    ruta = os.path.join(
        CARPETA_EJERCICIOS,
        nuevo_nombre
    )

    archivo.save(ruta)

    return nuevo_nombre


def eliminar_imagen_ejercicio(nombre_archivo):

    if not nombre_archivo:
        return

    ruta = os.path.join(
        CARPETA_EJERCICIOS,
        secure_filename(nombre_archivo)
    )

    if os.path.isfile(ruta):
        os.remove(ruta)

def guardar_imagen_perfil(archivo):

    if not archivo or not archivo.filename:
        return None

    nombre = secure_filename(archivo.filename)

    if not imagen_permitida(nombre):
        return None

    extension = nombre.rsplit(".", 1)[1].lower()

    nuevo_nombre = f"{uuid.uuid4().hex}.{extension}"

    ruta = os.path.join(
        CARPETA_PERFILES,
        nuevo_nombre
    )

    archivo.save(ruta)

    if not os.path.isfile(ruta):
        return None

    return nuevo_nombre


def eliminar_imagen_perfil(nombre_archivo):

    if not nombre_archivo:
        return

    ruta = os.path.join(
        CARPETA_PERFILES,
        secure_filename(nombre_archivo)
    )

    if os.path.isfile(ruta):
        os.remove(ruta)


# ==================================================
# CONEXIÓN A MYSQL
# ==================================================

def obtener_conexion():

    return mysql.connector.connect(

        host=os.environ.get(
            "FUERZAX_DB_HOST",
            "localhost"
        ),

        user=os.environ.get(
            "FUERZAX_DB_USER",
            "root"
        ),

        password=os.environ.get(
            "FUERZAX_DB_PASSWORD",
            ""
        ),

        database=os.environ.get(
            "FUERZAX_DB_NAME",
            "fuerzax_db"
        ),

        port=int(
            os.environ.get(
                "FUERZAX_DB_PORT",
                "3306"
            )
        )
    )
# ==================================================
# FUNCIONES DE VALIDACIÓN
# ==================================================

def usuario_conectado():
    return "id_usuario" in session


def es_aprendiz():
    return session.get("rol") == "Aprendiz"


def es_tutor():
    return session.get("rol") == "Tutor"


# ==================================================
# LANDING PAGE
# ==================================================

@app.route("/")
def inicio():
    return render_template("landing/index.html")


def enviar_correo_recuperacion(destinatario, enlace):

    if not CORREO_EMISOR or not PASSWORD_CORREO:
        raise ValueError(
            "Faltan las variables FUERZAX_CORREO "
            "y FUERZAX_PASSWORD_CORREO"
        )

    mensaje = EmailMessage()

    mensaje["Subject"] = "Recuperación de contraseña | FuerzaX"
    mensaje["From"] = CORREO_EMISOR
    mensaje["To"] = destinatario

    mensaje.set_content(
        f"""
Hola:

Recibimos una solicitud para cambiar la contraseña de tu cuenta FuerzaX.

Abre el siguiente enlace:

{enlace}

Este enlace vence en 15 minutos.

Si no solicitaste este cambio, ignora este mensaje.
"""
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as servidor:

        servidor.login(
            CORREO_EMISOR,
            PASSWORD_CORREO
        )

        servidor.send_message(mensaje)


# ==================================================
# LOGIN
# ==================================================

@app.route(
    "/tutor/maquinas/<int:id_maquina>/editar",
    methods=["GET", "POST"]
)
def editar_maquina(id_maquina):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT *
        FROM maquinas
        WHERE id_maquina = %s
        AND id_tutor = %s
        """,
        (
            id_maquina,
            session["id_usuario"]
        )
    )

    maquina = cursor.fetchone()

    if not maquina:
        cursor.close()
        conexion.close()
        return redirect("/tutor/maquinas")

    if request.method == "POST":

        nombre = request.form["nombre"].strip()
        tipo = request.form.get("tipo", "").strip()
        grupo_muscular = request.form.get(
            "grupo_muscular",
            ""
        ).strip()

        descripcion = request.form.get(
            "descripcion",
            ""
        ).strip()

        imagen_actual = maquina["imagen"]

        archivo_imagen = request.files.get("imagen")

        nueva_imagen = imagen_actual

        if archivo_imagen and archivo_imagen.filename:

            nombre_imagen = guardar_imagen_maquina(
                archivo_imagen
            )

            if not nombre_imagen:

                cursor.close()
                conexion.close()

                flash(
                    "La imagen debe ser PNG, JPG, JPEG o WEBP.",
                    "error"
                )

                return redirect(
                    f"/tutor/maquinas/{id_maquina}/editar"
                )

            nueva_imagen = nombre_imagen

        cursor.execute(
            """
            UPDATE maquinas
            SET nombre = %s,
                tipo = %s,
                grupo_muscular = %s,
                descripcion = %s,
                imagen = %s
            WHERE id_maquina = %s
            AND id_tutor = %s
            """,
            (
                nombre,
                tipo,
                grupo_muscular,
                descripcion,
                nueva_imagen,
                id_maquina,
                session["id_usuario"]
            )
        )

        conexion.commit()

        if (
            nueva_imagen != imagen_actual
            and imagen_actual
        ):
            eliminar_imagen_maquina(
                imagen_actual
            )

        cursor.close()
        conexion.close()

        flash(
            "Máquina actualizada correctamente.",
            "success"
        )

        return redirect("/tutor/maquinas")

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/editar_maquina.html",
        nombre=session["nombre"],
        maquina=maquina
    )
    
@app.route(
    "/tutor/maquinas/<int:id_maquina>/eliminar",
    methods=["POST"]
)
def eliminar_maquina(id_maquina):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT imagen
        FROM maquinas
        WHERE id_maquina = %s
        AND id_tutor = %s
        """,
        (
            id_maquina,
            session["id_usuario"]
        )
    )

    maquina = cursor.fetchone()

    if not maquina:

        cursor.close()
        conexion.close()

        return redirect("/tutor/maquinas")

    cursor.execute(
        """
        DELETE FROM maquinas
        WHERE id_maquina = %s
        AND id_tutor = %s
        """,
        (
            id_maquina,
            session["id_usuario"]
        )
    )

    conexion.commit()

    imagen = maquina["imagen"]

    cursor.close()
    conexion.close()

    if imagen:
        eliminar_imagen_maquina(imagen)

    flash(
        "Máquina eliminada correctamente.",
        "success"
    )

    return redirect("/tutor/maquinas")

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        correo = request.form["correo"].strip().lower()
        password = request.form["password"]

        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT *
            FROM usuarios
            WHERE correo = %s
            AND estado = 'Activo'
            """,
            (correo,)
        )

        usuario = cursor.fetchone()

        if not usuario or not check_password_hash(
            usuario["password"],
            password
        ):
            cursor.close()
            conexion.close()

            flash(
                "Correo o contraseña incorrectos.",
                "error"
            )
            return redirect("/login")

        session["id_usuario"] = usuario["id_usuario"]
        session["nombre"] = usuario["nombres"]
        session["rol"] = usuario["rol"]

        cursor.close()
        conexion.close()

        if usuario["rol"] == "Tutor":

            flash(
                f"Bienvenido, {usuario['nombres']}. Inicio de sesión exitoso.",
                "success"
            )

            return redirect("/tutor/dashboard")

        if usuario["rol"] == "Aprendiz":

            flash(
                f"Bienvenido, {usuario['nombres']}. Inicio de sesión exitoso.",
                "success"
            )

            return redirect("/aprendiz/dashboard")

        session.clear()

        flash(
            "El rol de esta cuenta no es válido.",
            "error"
        )

        return redirect("/login")

    return render_template("auth/login.html")


# ==================================================
# REGISTRO
# ==================================================

@app.route("/registro", methods=["GET", "POST"])
def registro():

    if request.method == "POST":

        nombres = request.form["nombres"].strip()
        apellidos = request.form["apellidos"].strip()
        correo = request.form["correo"].strip().lower()
        telefono = request.form["telefono"].strip()
        rol = request.form["rol"]
        password = request.form["password"]
        confirmar_password = request.form["confirmar_password"]

        if rol not in ["Tutor", "Aprendiz"]:
            flash("El rol seleccionado no es válido.", "error")
            return redirect("/registro")

        if password != confirmar_password:
            flash("Las contraseñas no coinciden.", "error")
            return redirect("/registro")

        if len(password) < 6:
            flash("La contraseña debe tener mínimo 6 caracteres.", "error")
            return redirect("/registro")

        password_segura = generate_password_hash(password)

        conexion = obtener_conexion()
        cursor = conexion.cursor()

        cursor.execute(
            """
            SELECT id_usuario
            FROM usuarios
            WHERE correo = %s
            """,
            (correo,)
        )

        if cursor.fetchone():
            cursor.close()
            conexion.close()

            flash("Este correo ya está registrado.", "error")
            return redirect("/registro")

        cursor.execute(
            """
            INSERT INTO usuarios
            (
                nombres,
                apellidos,
                correo,
                telefono,
                password,
                rol
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                nombres,
                apellidos,
                correo,
                telefono,
                password_segura,
                rol
            )
        )

        conexion.commit()
        cursor.close()
        conexion.close()

        flash(
            "Cuenta creada correctamente. Ya puedes iniciar sesión.",
            "success"
        )
        return redirect("/login")

    return render_template("auth/registro.html")

@app.route("/cambiar-password", methods=["POST"])
def cambiar_password():

    if not usuario_conectado():
        return redirect("/login")

    password_actual = request.form.get(
        "password_actual",
        ""
    )

    nueva_password = request.form.get(
        "nueva_password",
        ""
    )

    confirmar_password = request.form.get(
        "confirmar_password",
        ""
    )


    # ==========================================
    # VALIDACIONES
    # ==========================================

    if not password_actual or not nueva_password or not confirmar_password:

        flash(
            "Todos los campos de contraseña son obligatorios.",
            "error"
        )

        return redirect("/configuracion")


    if nueva_password != confirmar_password:

        flash(
            "Las contraseñas nuevas no coinciden.",
            "error"
        )

        return redirect("/configuracion")


    if len(nueva_password) < 6:

        flash(
            "La nueva contraseña debe tener mínimo 6 caracteres.",
            "error"
        )

        return redirect("/configuracion")


    if nueva_password == password_actual:

        flash(
            "La nueva contraseña debe ser diferente a la contraseña actual.",
            "error"
        )

        return redirect("/configuracion")


    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)


    # ==========================================
    # CONSULTAR CONTRASEÑA ACTUAL
    # ==========================================

    cursor.execute(
        """
        SELECT password
        FROM usuarios
        WHERE id_usuario = %s
        AND estado = 'Activo'
        """,
        (
            session["id_usuario"],
        )
    )

    usuario = cursor.fetchone()


    if not usuario:

        cursor.close()
        conexion.close()

        session.clear()

        return redirect("/login")


    # ==========================================
    # VERIFICAR CONTRASEÑA ACTUAL
    # ==========================================

    if not check_password_hash(
        usuario["password"],
        password_actual
    ):

        cursor.close()
        conexion.close()

        flash(
            "La contraseña actual es incorrecta.",
            "error"
        )

        return redirect("/configuracion")


    # ==========================================
    # CREAR NUEVO HASH
    # ==========================================

    nueva_password_segura = generate_password_hash(
        nueva_password
    )


    # ==========================================
    # ACTUALIZAR CONTRASEÑA
    # ==========================================

    cursor.execute(
        """
        UPDATE usuarios
        SET
            password = %s,
            password_actualizada = NOW()
        WHERE id_usuario = %s
        """,
        (
            nueva_password_segura,
            session["id_usuario"]
        )
    )

    conexion.commit()

    cursor.close()
    conexion.close()


    flash(
        "Contraseña actualizada correctamente.",
        "success"
    )

    return redirect("/configuracion")

@app.route("/configuracion", methods=["GET", "POST"])
def configuracion():

    if not usuario_conectado():
        return redirect("/login")

    id_usuario = session["id_usuario"]

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)


    # ==========================================
    # ACTUALIZAR INFORMACIÓN
    # ==========================================

    if request.method == "POST":

        nombres = request.form.get(
            "nombres",
            ""
        ).strip()

        apellidos = request.form.get(
            "apellidos",
            ""
        ).strip()

        telefono = request.form.get(
            "telefono",
            ""
        ).strip()


        if not nombres or not apellidos:

            cursor.close()
            conexion.close()

            flash(
                "El nombre y los apellidos son obligatorios.",
                "error"
            )

            return redirect("/configuracion")


        cursor.execute(
            """
            UPDATE usuarios
            SET
                nombres = %s,
                apellidos = %s,
                telefono = %s
            WHERE id_usuario = %s
            """,
            (
                nombres,
                apellidos,
                telefono or None,
                id_usuario
            )
        )

        conexion.commit()


        # Actualizar nombre guardado en sesión
        session["nombre"] = nombres


        cursor.close()
        conexion.close()


        flash(
            "Información actualizada correctamente.",
            "success"
        )

        return redirect("/configuracion")


    # ==========================================
    # CONSULTAR INFORMACIÓN DEL USUARIO
    # ==========================================

    cursor.execute(
        """
        SELECT
            id_usuario,
            nombres,
            apellidos,
            correo,
            telefono,
            rol,
            foto_perfil,
            fecha_registro
        FROM usuarios
        WHERE id_usuario = %s
        """,
        (
            id_usuario,
        )
    )

    usuario = cursor.fetchone()


    if not usuario:

        cursor.close()
        conexion.close()

        session.clear()

        return redirect("/login")


    cursor.close()
    conexion.close()


    return render_template(
        "configuracion.html",
        nombre=session["nombre"],
        usuario=usuario
    )
# ==================================================
# RECUPERAR CONTRASEÑA
# ==================================================
@app.route("/recuperar", methods=["GET", "POST"])
def recuperar():

    if request.method == "POST":

        correo = request.form["correo"].strip().lower()

        conexion = obtener_conexion()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id_usuario, correo, password_actualizada
            FROM usuarios
            WHERE correo = %s
            AND estado = 'Activo'
            """,
            (correo,)
        )

        usuario = cursor.fetchone()

        cursor.close()
        conexion.close()

        if not usuario:
            flash("No existe una cuenta activa con ese correo.", "error")
            return redirect("/recuperar")
        token = serializador.dumps(
            {
                "correo": usuario["correo"],
                "fecha": str(usuario["password_actualizada"])
            },
            salt="recuperar-password"
        )
        CORREO_EMISOR = os.environ.get("FUERZAX_CORREO")
        PASSWORD_CORREO = os.environ.get("FUERZAX_PASSWORD_CORREO")
        URL_BASE = os.environ.get(
            "FUERZAX_URL",
            "http://127.0.0.1:5000"
        )

        enlace = f"{URL_BASE}/restablecer-password/{token}"

        try:

            enviar_correo_recuperacion(
                usuario["correo"],
                enlace
            )

        except Exception as error:

            print("Error enviando correo:", error)

            flash(
                "No fue posible enviar el correo. "
                "Revisa la configuración de Gmail.",
                "error"
            )

            return redirect("/recuperar")
            
        flash(
            "Te enviamos un enlace de recuperación a tu correo.", "success"
        )

        return redirect("/recuperar")

    return render_template("auth/recuperar.html")


# ==================================================
# CERRAR SESIÓN
# ==================================================

@app.context_processor
def datos_globales():

    if not usuario_conectado():

        return {
            "total_mensajes": 0
        }

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM mensajes
        WHERE id_destinatario = %s
        AND leido = FALSE
        """,
        (
            session["id_usuario"],
        )
    )

    resultado = cursor.fetchone()

    cursor.close()
    conexion.close()

    return {
        "total_mensajes": resultado["total"]
    }

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ==================================================
# APRENDIZ
# ==================================================

@app.route("/aprendiz/dashboard")
def dashboard_aprendiz():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM asignaciones_rutina
        WHERE id_aprendiz = %s
        AND estado = 'Activa'
        """,
        (session["id_usuario"],)
    )

    total_rutinas = cursor.fetchone()["total"]

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM asignaciones_plan
        WHERE id_aprendiz = %s
        AND estado = 'Activo'
        """,
        (session["id_usuario"],)
    )

    total_planes = cursor.fetchone()["total"]

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM progreso
        WHERE id_usuario = %s
        """,
        (session["id_usuario"],)
    )

    total_progresos = cursor.fetchone()["total"]

    cursor.execute(
        """
        SELECT
            r.id_rutina,
            r.nombre,
            r.descripcion
        FROM asignaciones_rutina ar
        INNER JOIN rutinas r
            ON ar.id_rutina = r.id_rutina
        WHERE ar.id_aprendiz = %s
        AND ar.estado = 'Activa'
        ORDER BY ar.id_asignacion_rutina DESC
        LIMIT 1
        """,
        (session["id_usuario"],)
    )

    rutina = cursor.fetchone()
    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM mensajes
        WHERE id_destinatario = %s
        AND leido = FALSE
        """,
        (session["id_usuario"],)
    )

    total_mensajes = cursor.fetchone()["total"]

    cursor.close()
    conexion.close()

    return render_template(
        "aprendiz/dashboard.html",
        nombre=session["nombre"],
        rutina=rutina,
        total_rutinas=total_rutinas,
        total_planes=total_planes,
        total_progresos=total_progresos,
        total_mensajes=total_mensajes
    )

@app.route("/aprendiz/perfil")
def perfil_aprendiz():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            id_usuario,
            nombres,
            apellidos,
            correo,
            telefono,
            foto_perfil
        FROM usuarios
        WHERE id_usuario = %s
        """,
        (session["id_usuario"],)
    )

    perfil = cursor.fetchone()

    cursor.execute(
        """
        SELECT
            edad,
            sexo,
            estatura,
            peso_actual,
            peso_objetivo,
            nivel,
            objetivo
        FROM perfil_fisico
        WHERE id_usuario = %s
        """,
        (session["id_usuario"],)
    )

    perfil_fisico = cursor.fetchone()

    cursor.close()
    conexion.close()

    return render_template(
        "aprendiz/perfil.html",
        nombre=session["nombre"],
        perfil=perfil,
        perfil_fisico=perfil_fisico
    )

@app.route("/aprendiz/rutinas")
def rutinas_aprendiz():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            r.id_rutina,
            r.nombre,
            r.descripcion,
            r.nivel,
            r.objetivo,
            r.dias_semana,
            ar.fecha_inicio,
            ar.estado
        FROM asignaciones_rutina ar
        INNER JOIN rutinas r
            ON ar.id_rutina = r.id_rutina
        WHERE ar.id_aprendiz = %s
        AND ar.estado = 'Activa'
        ORDER BY ar.id_asignacion_rutina DESC
        """,
        (session["id_usuario"],)
    )

    rutinas = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "aprendiz/rutinas.html",
        nombre=session["nombre"],
        rutinas=rutinas
    )

@app.route("/aprendiz/alimentacion")
def alimentacion_aprendiz():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            p.id_plan,
            p.nombre,
            p.descripcion,
            p.calorias,
            ap.fecha_inicio,
            ap.estado
        FROM asignaciones_plan ap
        INNER JOIN planes_alimentacion p
            ON ap.id_plan = p.id_plan
        WHERE ap.id_aprendiz = %s
        AND ap.estado = 'Activo'
        ORDER BY ap.id_asignacion_plan DESC
        LIMIT 1
        """,
        (session["id_usuario"],)
    )

    plan = cursor.fetchone()

    comidas = []

    if plan:

        cursor.execute(
            """
            SELECT *
            FROM comidas
            WHERE id_plan = %s
            ORDER BY FIELD(
                momento,
                'Desayuno',
                'Media Mañana',
                'Almuerzo',
                'Merienda',
                'Cena'
            )
            """,
            (plan["id_plan"],)
        )

        comidas = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "aprendiz/alimentacion.html",
        nombre=session["nombre"],
        plan=plan,
        comidas=comidas
    )

@app.route("/aprendiz/progreso")
def progreso_aprendiz():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    id_usuario = session["id_usuario"]


    # ==========================================
    # TODOS LOS REGISTROS DE PROGRESO
    # ==========================================

    cursor.execute(
        """
        SELECT *
        FROM progreso
        WHERE id_usuario = %s
        ORDER BY fecha DESC, id_progreso DESC
        """,
        (id_usuario,)
    )

    progresos = cursor.fetchall()


    # ==========================================
    # TOTAL DE REGISTROS
    # ==========================================

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM progreso
        WHERE id_usuario = %s
        """,
        (id_usuario,)
    )

    total_registros = cursor.fetchone()["total"]


    # ==========================================
    # TOTAL DE RUTINAS ACTIVAS
    # ==========================================

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM asignaciones_rutina
        WHERE id_aprendiz = %s
        AND estado = 'Activa'
        """,
        (id_usuario,)
    )

    total_rutinas = cursor.fetchone()["total"]


    # ==========================================
    # ÚLTIMO PROGRESO
    # ==========================================

    cursor.execute(
        """
        SELECT *
        FROM progreso
        WHERE id_usuario = %s
        ORDER BY fecha DESC, id_progreso DESC
        LIMIT 1
        """,
        (id_usuario,)
    )

    ultimo_progreso = cursor.fetchone()


    # ==========================================
    # ÚLTIMOS 2 PESOS REGISTRADOS
    # ==========================================

    cursor.execute(
        """
        SELECT peso
        FROM progreso
        WHERE id_usuario = %s
        AND peso IS NOT NULL
        ORDER BY fecha DESC, id_progreso DESC
        LIMIT 2
        """,
        (id_usuario,)
    )

    ultimos_pesos = cursor.fetchall()


    # ==========================================
    # CAMBIO DE PESO
    # ==========================================

    cambio_peso = None

    if len(ultimos_pesos) >= 2:

        peso_actual = float(
            ultimos_pesos[0]["peso"]
        )

        peso_anterior = float(
            ultimos_pesos[1]["peso"]
        )

        cambio_peso = round(
            peso_actual - peso_anterior,
            2
        )


    cursor.close()
    conexion.close()


    return render_template(
        "aprendiz/progreso.html",
        nombre=session["nombre"],
        progresos=progresos,
        total_registros=total_registros,
        total_rutinas=total_rutinas,
        ultimo_progreso=ultimo_progreso,
        cambio_peso=cambio_peso
    )
@app.route("/aprendiz/progreso/nuevo", methods=["GET", "POST"])
def nuevo_progreso():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    if request.method == "POST":

        fecha = request.form["fecha"]
        peso = request.form.get("peso") or None
        cintura = request.form.get("cintura") or None
        pecho = request.form.get("pecho") or None
        brazo = request.form.get("brazo") or None
        pierna = request.form.get("pierna") or None

        conexion = obtener_conexion()
        cursor = conexion.cursor()

        cursor.execute(
            """
            INSERT INTO progreso
            (
                id_usuario,
                peso,
                cintura,
                pecho,
                brazo,
                pierna,
                fecha
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                session["id_usuario"],
                peso,
                cintura,
                pecho,
                brazo,
                pierna,
                fecha
            )
        )

        conexion.commit()
        cursor.close()
        conexion.close()

        return redirect("/aprendiz/progreso")

    return render_template(
        "aprendiz/nuevo_progreso.html",
        nombre=session["nombre"]
    )

@app.route("/aprendiz/biblioteca")
def biblioteca_aprendiz():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    id_aprendiz = session["id_usuario"]

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)


    # ==========================================
    # EJERCICIOS DE LAS RUTINAS DEL APRENDIZ
    # ==========================================

    cursor.execute(
        """
        SELECT DISTINCT
            e.id_ejercicio,
            e.nombre,
            e.grupo_muscular,
            e.dificultad,
            e.equipo,
            e.descripcion,
            e.video,
            e.imagen
        FROM asignaciones_rutina ar
        INNER JOIN rutina_detalles rd
            ON ar.id_rutina = rd.id_rutina
        INNER JOIN ejercicios e
            ON rd.id_ejercicio = e.id_ejercicio
        WHERE ar.id_aprendiz = %s
        AND ar.estado = 'Activa'
        ORDER BY e.nombre
        """,
        (id_aprendiz,)
    )

    ejercicios = cursor.fetchall()


    # ==========================================
    # MÁQUINAS REGISTRADAS POR SU TUTOR
    # ==========================================

    cursor.execute(
        """
        SELECT DISTINCT
            m.id_maquina,
            m.nombre,
            m.tipo,
            m.grupo_muscular,
            m.descripcion,
            m.imagen
        FROM asignaciones a
        INNER JOIN maquinas m
            ON a.id_tutor = m.id_tutor
        WHERE a.id_aprendiz = %s
        AND a.estado = 'Aceptada'
        ORDER BY m.nombre
        """,
        (id_aprendiz,)
    )

    maquinas = cursor.fetchall()


    cursor.close()
    conexion.close()


    return render_template(
        "aprendiz/biblioteca.html",
        nombre=session["nombre"],
        ejercicios=ejercicios,
        maquinas=maquinas
    )
@app.route("/aprendiz/rutinas/<int:id_rutina>")
def detalle_rutina_aprendiz(id_rutina):

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT r.*
        FROM asignaciones_rutina ar
        INNER JOIN rutinas r
            ON ar.id_rutina = r.id_rutina
        WHERE ar.id_aprendiz = %s
        AND ar.id_rutina = %s
        AND ar.estado = 'Activa'
        """,
        (
            session["id_usuario"],
            id_rutina
        )
    )

    rutina = cursor.fetchone()

    if not rutina:
        cursor.close()
        conexion.close()
        return redirect("/aprendiz/rutinas")

    cursor.execute(
        """
        SELECT
            rd.dia,
            rd.series,
            rd.repeticiones,
            rd.descanso,
            rd.observaciones,
            e.nombre,
            e.grupo_muscular,
            e.descripcion,
            e.video
        FROM rutina_detalles rd
        INNER JOIN ejercicios e
            ON rd.id_ejercicio = e.id_ejercicio
        WHERE rd.id_rutina = %s
        ORDER BY FIELD(
            rd.dia,
            'Lunes',
            'Martes',
            'Miércoles',
            'Jueves',
            'Viernes',
            'Sábado',
            'Domingo'
        )
        """,
        (id_rutina,)
    )

    ejercicios = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "aprendiz/detalle_rutina.html",
        nombre=session["nombre"],
        rutina=rutina,
        ejercicios=ejercicios
    )
@app.route(
    "/tutor/aprendices/<int:id_aprendiz>/asignar-plan",
    methods=["GET", "POST"]
)
def asignar_plan_aprendiz(id_aprendiz):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    id_tutor = session["id_usuario"]

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)


    # Verificar relación Tutor - Aprendiz
    cursor.execute(
        """
        SELECT
            u.id_usuario,
            u.nombres,
            u.apellidos
        FROM asignaciones a

        INNER JOIN usuarios u
            ON a.id_aprendiz = u.id_usuario

        WHERE a.id_tutor = %s
        AND a.id_aprendiz = %s
        AND a.estado = 'Aceptada'
        """,
        (
            id_tutor,
            id_aprendiz
        )
    )

    aprendiz = cursor.fetchone()

    if not aprendiz:

        cursor.close()
        conexion.close()

        return redirect("/tutor/aprendices")


    if request.method == "POST":

        id_plan = request.form["id_plan"]
        fecha_inicio = request.form.get("fecha_inicio") or None


        # Verificar que el plan pertenezca al tutor
        cursor.execute(
            """
            SELECT id_plan
            FROM planes_alimentacion
            WHERE id_plan = %s
            AND id_tutor = %s
            """,
            (
                id_plan,
                id_tutor
            )
        )

        plan = cursor.fetchone()

        if not plan:

            cursor.close()
            conexion.close()

            flash(
                "El plan seleccionado no es válido.",
                "error"
            )

            return redirect(
                f"/tutor/aprendices/{id_aprendiz}/asignar-plan"
            )


        # Verificar duplicado activo
        cursor.execute(
            """
            SELECT id_asignacion_plan
            FROM asignaciones_plan
            WHERE id_plan = %s
            AND id_aprendiz = %s
            AND estado = 'Activo'
            LIMIT 1
            """,
            (
                id_plan,
                id_aprendiz
            )
        )

        asignacion_existente = cursor.fetchone()

        if asignacion_existente:

            cursor.close()
            conexion.close()

            flash(
                "Este aprendiz ya tiene este plan alimenticio activo.",
                "error"
            )

            return redirect(
                f"/tutor/aprendices/{id_aprendiz}"
            )


        cursor.execute(
            """
            INSERT INTO asignaciones_plan
            (
                id_plan,
                id_aprendiz,
                fecha_inicio,
                estado
            )
            VALUES (%s, %s, %s, 'Activo')
            """,
            (
                id_plan,
                id_aprendiz,
                fecha_inicio
            )
        )

        conexion.commit()

        cursor.close()
        conexion.close()

        flash(
            "Plan alimenticio asignado correctamente.",
            "success"
        )

        return redirect(
            f"/tutor/aprendices/{id_aprendiz}"
        )


    cursor.execute(
        """
        SELECT
            id_plan,
            nombre
        FROM planes_alimentacion
        WHERE id_tutor = %s
        ORDER BY nombre
        """,
        (id_tutor,)
    )

    planes = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/asignar_plan_aprendiz.html",
        nombre=session["nombre"],
        aprendiz=aprendiz,
        planes=planes
    )


@app.route(
    "/tutor/aprendices/<int:id_aprendiz>/rutinas/<int:id_asignacion>/finalizar",
    methods=["POST"]
)
def finalizar_rutina_aprendiz(id_aprendiz, id_asignacion):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    # Verificar que el aprendiz pertenece al tutor
    cursor.execute(
        """
        SELECT id_asignacion
        FROM asignaciones
        WHERE id_tutor = %s
        AND id_aprendiz = %s
        AND estado = 'Aceptada'
        """,
        (
            session["id_usuario"],
            id_aprendiz
        )
    )

    relacion = cursor.fetchone()

    if not relacion:
        cursor.close()
        conexion.close()
        return redirect("/tutor/aprendices")

    # Verificar que la rutina pertenece al tutor
    cursor.execute(
        """
        SELECT ar.id_asignacion_rutina
        FROM asignaciones_rutina ar

        INNER JOIN rutinas r
            ON ar.id_rutina = r.id_rutina

        WHERE ar.id_asignacion_rutina = %s
        AND ar.id_aprendiz = %s
        AND ar.estado = 'Activa'
        AND r.id_tutor = %s
        """,
        (
            id_asignacion,
            id_aprendiz,
            session["id_usuario"]
        )
    )

    asignacion = cursor.fetchone()

    if not asignacion:
        cursor.close()
        conexion.close()
        return redirect(
            f"/tutor/aprendices/{id_aprendiz}"
        )

    cursor.execute(
        """
        UPDATE asignaciones_rutina
        SET estado = 'Finalizada'
        WHERE id_asignacion_rutina = %s
        """,
        (id_asignacion,)
    )

    conexion.commit()

    cursor.close()
    conexion.close()

    flash(
        "Rutina finalizada correctamente.",
        "success"
    )

    return redirect(
        f"/tutor/aprendices/{id_aprendiz}"
    )
    
@app.route(
    "/tutor/aprendices/<int:id_aprendiz>/planes/<int:id_asignacion>/finalizar",
    methods=["POST"]
)
def finalizar_plan_aprendiz(id_aprendiz, id_asignacion):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT id_asignacion
        FROM asignaciones
        WHERE id_tutor = %s
        AND id_aprendiz = %s
        AND estado = 'Aceptada'
        """,
        (
            session["id_usuario"],
            id_aprendiz
        )
    )

    relacion = cursor.fetchone()

    if not relacion:
        cursor.close()
        conexion.close()
        return redirect("/tutor/aprendices")

    cursor.execute(
        """
        SELECT ap.id_asignacion_plan
        FROM asignaciones_plan ap

        INNER JOIN planes_alimentacion p
            ON ap.id_plan = p.id_plan

        WHERE ap.id_asignacion_plan = %s
        AND ap.id_aprendiz = %s
        AND ap.estado = 'Activo'
        AND p.id_tutor = %s
        """,
        (
            id_asignacion,
            id_aprendiz,
            session["id_usuario"]
        )
    )

    asignacion = cursor.fetchone()

    if not asignacion:
        cursor.close()
        conexion.close()

        return redirect(
            f"/tutor/aprendices/{id_aprendiz}"
        )

    cursor.execute(
        """
        UPDATE asignaciones_plan
        SET estado = 'Finalizado'
        WHERE id_asignacion_plan = %s
        """,
        (id_asignacion,)
    )

    conexion.commit()

    cursor.close()
    conexion.close()

    flash(
        "Plan alimenticio finalizado correctamente.",
        "success"
    )

    return redirect(
        f"/tutor/aprendices/{id_aprendiz}"
    )
@app.route("/aprendiz/articulos")
def articulos_aprendiz():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            ar.id_articulo,
            ar.titulo,
            ar.categoria,
            ar.contenido,
            ar.fecha_creacion,
            u.nombres AS nombre_tutor,
            u.apellidos AS apellido_tutor
        FROM asignaciones a

        INNER JOIN articulos ar
            ON a.id_tutor = ar.id_tutor

        INNER JOIN usuarios u
            ON ar.id_tutor = u.id_usuario

        WHERE a.id_aprendiz = %s
        AND a.estado = 'Aceptada'

        ORDER BY ar.fecha_creacion DESC
        """,
        (session["id_usuario"],)
    )

    articulos = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "aprendiz/articulos.html",
        nombre=session["nombre"],
        articulos=articulos
    )
@app.route("/aprendiz/articulos/<int:id_articulo>")
def detalle_articulo_aprendiz(id_articulo):

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            ar.*,
            u.nombres AS nombre_tutor,
            u.apellidos AS apellido_tutor
        FROM articulos ar

        INNER JOIN usuarios u
            ON ar.id_tutor = u.id_usuario

        INNER JOIN asignaciones a
            ON a.id_tutor = ar.id_tutor

        WHERE ar.id_articulo = %s
        AND a.id_aprendiz = %s
        AND a.estado = 'Aceptada'
        """,
        (
            id_articulo,
            session["id_usuario"]
        )
    )

    articulo = cursor.fetchone()

    cursor.close()
    conexion.close()

    if not articulo:
        return redirect("/aprendiz/articulos")

    return render_template(
        "aprendiz/detalle_articulo.html",
        nombre=session["nombre"],
        articulo=articulo
    )

@app.route("/tutor/articulos")
def tutor_articulos():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT *
        FROM articulos
        WHERE id_tutor = %s
        ORDER BY fecha_creacion DESC
        """,
        (session["id_usuario"],)
    )

    articulos = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/articulos.html",
        nombre=session["nombre"],
        articulos=articulos
    )
    
@app.route("/tutor/articulos/nuevo", methods=["GET", "POST"])
def crear_articulo():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    if request.method == "POST":

        titulo = request.form["titulo"].strip()
        categoria = request.form.get("categoria", "").strip()
        contenido = request.form["contenido"].strip()

        if not titulo or not contenido:

            flash(
                "El título y el contenido son obligatorios.",
                "error"
            )

            return redirect("/tutor/articulos/nuevo")

        conexion = obtener_conexion()
        cursor = conexion.cursor()

        cursor.execute(
            """
            INSERT INTO articulos
            (
                id_tutor,
                titulo,
                categoria,
                contenido
            )
            VALUES (%s, %s, %s, %s)
            """,
            (
                session["id_usuario"],
                titulo,
                categoria,
                contenido
            )
        )

        conexion.commit()

        cursor.close()
        conexion.close()

        flash(
            "Artículo publicado correctamente.",
            "success"
        )

        return redirect("/tutor/articulos")

    return render_template(
        "tutor/crear_articulo.html",
        nombre=session["nombre"]
    )
@app.route("/aprendiz/tutor")
def aprendiz_tutor():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    id_aprendiz = session["id_usuario"]

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    # Tutor actualmente vinculado
    cursor.execute(
        """
        SELECT
            a.id_asignacion,
            u.id_usuario,
            u.nombres,
            u.apellidos,
            u.correo,
            u.telefono
        FROM asignaciones a
        INNER JOIN usuarios u
            ON a.id_tutor = u.id_usuario
        WHERE a.id_aprendiz = %s
        AND a.estado = 'Aceptada'
        LIMIT 1
        """,
        (id_aprendiz,)
    )

    tutor = cursor.fetchone()

    # Invitaciones pendientes
    cursor.execute(
        """
        SELECT
            a.id_asignacion,
            a.fecha_asignacion,
            u.nombres,
            u.apellidos,
            u.correo
        FROM asignaciones a
        INNER JOIN usuarios u
            ON a.id_tutor = u.id_usuario
        WHERE a.id_aprendiz = %s
        AND a.estado = 'Pendiente'
        ORDER BY a.fecha_asignacion DESC
        """,
        (id_aprendiz,)
    )

    invitaciones = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "aprendiz/tutor.html",
        tutor=tutor,
        invitaciones=invitaciones
    )


@app.route(
    "/aprendiz/invitacion/<int:id_asignacion>/aceptar",
    methods=["POST"]
)
def aceptar_invitacion(id_asignacion):

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    id_aprendiz = session["id_usuario"]

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)


    # ==========================================
    # VERIFICAR INVITACIÓN
    # ==========================================

    cursor.execute(
        """
        SELECT id_asignacion
        FROM asignaciones
        WHERE id_asignacion = %s
        AND id_aprendiz = %s
        AND estado = 'Pendiente'
        """,
        (
            id_asignacion,
            id_aprendiz
        )
    )

    invitacion = cursor.fetchone()


    if not invitacion:

        cursor.close()
        conexion.close()

        flash(
            "La invitación no existe o ya fue procesada.",
            "error"
        )

        return redirect("/aprendiz/tutor")


    # ==========================================
    # VERIFICAR SI YA TIENE TUTOR
    # ==========================================

    cursor.execute(
        """
        SELECT id_asignacion
        FROM asignaciones
        WHERE id_aprendiz = %s
        AND estado = 'Aceptada'
        LIMIT 1
        """,
        (id_aprendiz,)
    )

    tutor_actual = cursor.fetchone()


    if tutor_actual:

        cursor.close()
        conexion.close()

        flash(
            "Ya tienes un tutor vinculado. Debes finalizar esa relación antes de aceptar otra.",
            "error"
        )

        return redirect("/aprendiz/tutor")


    # ==========================================
    # ACEPTAR
    # ==========================================

    cursor.execute(
        """
        UPDATE asignaciones
        SET estado = 'Aceptada'
        WHERE id_asignacion = %s
        AND id_aprendiz = %s
        AND estado = 'Pendiente'
        """,
        (
            id_asignacion,
            id_aprendiz
        )
    )

    conexion.commit()

    cursor.close()
    conexion.close()


    flash(
        "Tutor vinculado correctamente.",
        "success"
    )

    return redirect("/aprendiz/tutor")

@app.route(
    "/aprendiz/invitacion/<int:id_asignacion>/rechazar",
    methods=["POST"]
)
def rechazar_invitacion(id_asignacion):

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor()

    cursor.execute(
        """
        UPDATE asignaciones
        SET estado = 'Rechazada'
        WHERE id_asignacion = %s
        AND id_aprendiz = %s
        AND estado = 'Pendiente'
        """,
        (
            id_asignacion,
            session["id_usuario"]
        )
    )

    conexion.commit()
    cursor.close()
    conexion.close()

    return redirect("/aprendiz/tutor")





@app.route("/aprendiz/mensajes")
def aprendiz_mensajes():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            u.id_usuario,
            u.nombres,
            u.apellidos,
            u.correo
        FROM asignaciones a
        INNER JOIN usuarios u
            ON a.id_tutor = u.id_usuario
        WHERE a.id_aprendiz = %s
        AND a.estado = 'Aceptada'
        LIMIT 1
        """,
        (session["id_usuario"],)
    )

    tutor = cursor.fetchone()

    conversaciones = []

    if tutor:
        conversaciones.append(tutor)

    cursor.close()
    conexion.close()

    return render_template(
        "aprendiz/mensajes.html",
        nombre=session["nombre"],
        conversaciones=conversaciones
    )

@app.route("/mensajes/<int:id_usuario>", methods=["GET", "POST"])
def chat_usuario(id_usuario):

    if not usuario_conectado():
        return redirect("/login")

    id_actual = session["id_usuario"]

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    if es_tutor():

        cursor.execute(
            """
            SELECT id_asignacion
            FROM asignaciones
            WHERE id_tutor = %s
            AND id_aprendiz = %s
            AND estado = 'Aceptada'
            """,
            (id_actual, id_usuario)
        )

    elif es_aprendiz():

        cursor.execute(
            """
            SELECT id_asignacion
            FROM asignaciones
            WHERE id_aprendiz = %s
            AND id_tutor = %s
            AND estado = 'Aceptada'
            """,
            (id_actual, id_usuario)
        )

    else:
        cursor.close()
        conexion.close()
        return redirect("/")

    relacion = cursor.fetchone()

    if not relacion:
        cursor.close()
        conexion.close()
        return redirect("/")

    if request.method == "POST":

        contenido = request.form["contenido"].strip()

        if contenido:

            cursor.execute(
                """
                INSERT INTO mensajes
                (id_remitente, id_destinatario, contenido)
                VALUES (%s, %s, %s)
                """,
                (
                    id_actual,
                    id_usuario,
                    contenido
                )
            )

            conexion.commit()

        cursor.close()
        conexion.close()

        return redirect(f"/mensajes/{id_usuario}")

    cursor.execute(
        """
        SELECT nombres, apellidos
        FROM usuarios
        WHERE id_usuario = %s
        """,
        (id_usuario,)
    )

    contacto = cursor.fetchone()

    cursor.execute(
        """
        SELECT
            m.*,
            u.nombres AS nombre_remitente
        FROM mensajes m
        INNER JOIN usuarios u
            ON m.id_remitente = u.id_usuario
        WHERE
            (
                m.id_remitente = %s
                AND m.id_destinatario = %s
            )
            OR
            (
                m.id_remitente = %s
                AND m.id_destinatario = %s
            )
        ORDER BY m.fecha_envio ASC
        """,
        (
            id_actual,
            id_usuario,
            id_usuario,
            id_actual
        )
    )

    mensajes = cursor.fetchall()

    cursor.execute(
        """
        UPDATE mensajes
        SET leido = TRUE
        WHERE id_remitente = %s
        AND id_destinatario = %s
        """,
        (id_usuario, id_actual)
    )

    conexion.commit()
    cursor.close()
    conexion.close()

    return render_template(
        "chat.html",
        nombre=session["nombre"],
        contacto=contacto,
        mensajes=mensajes,
        id_actual=id_actual,
        id_contacto=id_usuario
    )



# ==================================================
# TUTOR
# ==================================================

@app.route("/tutor/dashboard")
def dashboard_tutor():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    # Aprendices vinculados
    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM asignaciones
        WHERE id_tutor = %s
        AND estado = 'Aceptada'
        """,
        (session["id_usuario"],)
    )

    total_aprendices = cursor.fetchone()["total"]

    # Rutinas creadas
    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM rutinas
        WHERE id_tutor = %s
        """,
        (session["id_usuario"],)
    )

    total_rutinas = cursor.fetchone()["total"]

    # Registros de progreso de sus aprendices
    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM progreso p
        INNER JOIN asignaciones a
            ON p.id_usuario = a.id_aprendiz
        WHERE a.id_tutor = %s
        AND a.estado = 'Aceptada'
        """,
        (session["id_usuario"],)
    )

    total_seguimientos = cursor.fetchone()["total"]

    # Lista de aprendices vinculados
    cursor.execute(
        """
        SELECT
            u.id_usuario,
            u.nombres,
            u.apellidos,
            u.correo
        FROM asignaciones a
        INNER JOIN usuarios u
            ON a.id_aprendiz = u.id_usuario
        WHERE a.id_tutor = %s
        AND a.estado = 'Aceptada'
        ORDER BY u.nombres
        LIMIT 5
        """,
        (session["id_usuario"],)
    )

    aprendices = cursor.fetchall()
    
    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM mensajes
        WHERE id_destinatario = %s
        AND leido = FALSE
        """,
        (session["id_usuario"],)
    )

    total_mensajes = cursor.fetchone()["total"]
    

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/dashboard.html",
        nombre=session["nombre"],
        total_aprendices=total_aprendices,
        total_rutinas=total_rutinas,
        total_seguimientos=total_seguimientos,
        total_mensajes=total_mensajes,
        aprendices=aprendices
    )

@app.route("/tutor/aprendices/<int:id_aprendiz>")
def detalle_aprendiz(id_aprendiz):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    # ==========================================
    # DATOS DEL APRENDIZ
    # ==========================================

    cursor.execute(
        """
        SELECT
            u.id_usuario,
            u.nombres,
            u.apellidos,
            u.correo,
            u.telefono,
            u.foto_perfil,
            pf.edad,
            pf.sexo,
            pf.estatura,
            pf.peso_actual,
            pf.peso_objetivo,
            pf.nivel,
            pf.objetivo
        FROM asignaciones a

        INNER JOIN usuarios u
            ON a.id_aprendiz = u.id_usuario

        LEFT JOIN perfil_fisico pf
            ON u.id_usuario = pf.id_usuario

        WHERE a.id_tutor = %s
        AND a.id_aprendiz = %s
        AND a.estado = 'Aceptada'
        """,
        (
            session["id_usuario"],
            id_aprendiz
        )
    )

    aprendiz = cursor.fetchone()

    if not aprendiz:

        cursor.close()
        conexion.close()

        return redirect("/tutor/aprendices")


    # ==========================================
    # RUTINAS ACTIVAS
    # ==========================================

    cursor.execute(
        """
        SELECT
            ar.id_asignacion_rutina,
            ar.fecha_inicio,
            ar.estado,
            r.id_rutina,
            r.nombre,
            r.objetivo,
            r.nivel
        FROM asignaciones_rutina ar

        INNER JOIN rutinas r
            ON ar.id_rutina = r.id_rutina

        WHERE ar.id_aprendiz = %s
        AND ar.estado = 'Activa'
        AND r.id_tutor = %s

        ORDER BY ar.id_asignacion_rutina DESC
        """,
        (
            id_aprendiz,
            session["id_usuario"]
        )
    )

    rutinas_activas = cursor.fetchall()


    # ==========================================
    # PLANES ACTIVOS
    # ==========================================

    cursor.execute(
        """
        SELECT
            ap.id_asignacion_plan,
            ap.fecha_inicio,
            ap.estado,
            p.id_plan,
            p.nombre,
            p.descripcion,
            p.calorias
        FROM asignaciones_plan ap

        INNER JOIN planes_alimentacion p
            ON ap.id_plan = p.id_plan

        WHERE ap.id_aprendiz = %s
        AND ap.estado = 'Activo'
        AND p.id_tutor = %s

        ORDER BY ap.id_asignacion_plan DESC
        """,
        (
            id_aprendiz,
            session["id_usuario"]
        )
    )

    planes_activos = cursor.fetchall()



    # ==========================================
    # PROGRESO
    # ==========================================

    cursor.execute(
        """
        SELECT *
        FROM progreso
        WHERE id_usuario = %s
        ORDER BY fecha DESC, id_progreso DESC
        """,
        (id_aprendiz,)
    )

    progresos = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/detalle_aprendiz.html",
        nombre=session["nombre"],
        aprendiz=aprendiz,
        progresos=progresos,
        rutinas_activas=rutinas_activas,
        planes_activos=planes_activos
    )@app.route(
    "/tutor/aprendices/<int:id_aprendiz>/asignar-rutina",
    methods=["GET", "POST"]
)
    
    
@app.route(
    "/tutor/articulos/<int:id_articulo>/editar",
    methods=["GET", "POST"]
)
def editar_articulo(id_articulo):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    # Verificar que el artículo pertenece al tutor
    cursor.execute(
        """
        SELECT *
        FROM articulos
        WHERE id_articulo = %s
        AND id_tutor = %s
        """,
        (
            id_articulo,
            session["id_usuario"]
        )
    )

    articulo = cursor.fetchone()

    if not articulo:

        cursor.close()
        conexion.close()

        flash(
            "El artículo no existe o no tienes permiso para editarlo.",
            "error"
        )

        return redirect("/tutor/articulos")


    if request.method == "POST":

        titulo = request.form.get("titulo", "").strip()
        categoria = request.form.get("categoria", "").strip()
        contenido = request.form.get("contenido", "").strip()

        if not titulo or not contenido:

            cursor.close()
            conexion.close()

            flash(
                "El título y el contenido son obligatorios.",
                "error"
            )

            return redirect(
                f"/tutor/articulos/{id_articulo}/editar"
            )

        cursor.execute(
            """
            UPDATE articulos
            SET
                titulo = %s,
                categoria = %s,
                contenido = %s
            WHERE id_articulo = %s
            AND id_tutor = %s
            """,
            (
                titulo,
                categoria or None,
                contenido,
                id_articulo,
                session["id_usuario"]
            )
        )

        conexion.commit()

        cursor.close()
        conexion.close()

        flash(
            "Artículo actualizado correctamente.",
            "success"
        )

        return redirect("/tutor/articulos")


    cursor.close()
    conexion.close()

    return render_template(
        "tutor/editar_articulo.html",
        nombre=session["nombre"],
        articulo=articulo
    )
    
@app.route(
    "/tutor/articulos/<int:id_articulo>/eliminar",
    methods=["POST"]
)
def eliminar_articulo(id_articulo):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT id_articulo
        FROM articulos
        WHERE id_articulo = %s
        AND id_tutor = %s
        """,
        (
            id_articulo,
            session["id_usuario"]
        )
    )

    articulo = cursor.fetchone()

    if not articulo:

        cursor.close()
        conexion.close()

        flash(
            "El artículo no existe o no tienes permiso para eliminarlo.",
            "error"
        )

        return redirect("/tutor/articulos")


    cursor.execute(
        """
        DELETE FROM articulos
        WHERE id_articulo = %s
        AND id_tutor = %s
        """,
        (
            id_articulo,
            session["id_usuario"]
        )
    )

    conexion.commit()

    cursor.close()
    conexion.close()

    flash(
        "Artículo eliminado correctamente.",
        "success"
    )

    return redirect("/tutor/articulos")

@app.route(
    "/tutor/alimentacion/<int:id_plan>/comidas/<int:id_comida>/editar",
    methods=["GET", "POST"]
)
def editar_comida(id_plan, id_comida):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT c.*
        FROM comidas c

        INNER JOIN planes_alimentacion p
            ON c.id_plan = p.id_plan

        WHERE c.id_comida = %s
        AND c.id_plan = %s
        AND p.id_tutor = %s
        """,
        (
            id_comida,
            id_plan,
            session["id_usuario"]
        )
    )

    comida = cursor.fetchone()

    if not comida:

        cursor.close()
        conexion.close()

        return redirect(
            f"/tutor/alimentacion/{id_plan}"
        )


    if request.method == "POST":

        momento = request.form["momento"]

        alimento = request.form[
            "alimento"
        ].strip()

        cantidad = request.form.get(
            "cantidad",
            ""
        ).strip()

        calorias = request.form.get(
            "calorias"
        ) or None


        cursor.execute(
            """
            UPDATE comidas
            SET
                momento = %s,
                alimento = %s,
                cantidad = %s,
                calorias = %s
            WHERE id_comida = %s
            AND id_plan = %s
            """,
            (
                momento,
                alimento,
                cantidad,
                calorias,
                id_comida,
                id_plan
            )
        )

        conexion.commit()

        cursor.close()
        conexion.close()

        flash(
            "Comida actualizada correctamente.",
            "success"
        )

        return redirect(
            f"/tutor/alimentacion/{id_plan}"
        )


    cursor.close()
    conexion.close()

    return render_template(
        "tutor/editar_comida.html",
        nombre=session["nombre"],
        comida=comida,
        id_plan=id_plan
    )
def asignar_rutina_aprendiz(id_aprendiz):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    id_tutor = session["id_usuario"]

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    # Verificar que el aprendiz realmente pertenece al tutor
    cursor.execute(
        """
        SELECT
            u.id_usuario,
            u.nombres,
            u.apellidos
        FROM asignaciones a

        INNER JOIN usuarios u
            ON a.id_aprendiz = u.id_usuario

        WHERE a.id_tutor = %s
        AND a.id_aprendiz = %s
        AND a.estado = 'Aceptada'
        """,
        (
            id_tutor,
            id_aprendiz
        )
    )

    aprendiz = cursor.fetchone()

    if not aprendiz:

        cursor.close()
        conexion.close()

        return redirect("/tutor/aprendices")


    if request.method == "POST":

        id_rutina = request.form["id_rutina"]
        fecha_inicio = request.form.get("fecha_inicio") or None

        # Verificar que la rutina pertenezca al tutor
        cursor.execute(
            """
            SELECT id_rutina
            FROM rutinas
            WHERE id_rutina = %s
            AND id_tutor = %s
            """,
            (
                id_rutina,
                id_tutor
            )
        )

        rutina = cursor.fetchone()

        if not rutina:

            cursor.close()
            conexion.close()

            flash(
                "La rutina seleccionada no es válida.",
                "error"
            )

            return redirect(
                f"/tutor/aprendices/{id_aprendiz}/asignar-rutina"
            )


        # Verificar si ya tiene esta misma rutina activa
        cursor.execute(
            """
            SELECT id_asignacion_rutina
            FROM asignaciones_rutina
            WHERE id_rutina = %s
            AND id_aprendiz = %s
            AND estado = 'Activa'
            LIMIT 1
            """,
            (
                id_rutina,
                id_aprendiz
            )
        )

        asignacion_existente = cursor.fetchone()

        if asignacion_existente:

            cursor.close()
            conexion.close()

            flash(
                "Este aprendiz ya tiene esta rutina activa.",
                "error"
            )

            return redirect(
                f"/tutor/aprendices/{id_aprendiz}"
            )


        # Crear asignación
        cursor.execute(
            """
            INSERT INTO asignaciones_rutina
            (
                id_rutina,
                id_aprendiz,
                fecha_inicio,
                estado
            )
            VALUES (%s, %s, %s, 'Activa')
            """,
            (
                id_rutina,
                id_aprendiz,
                fecha_inicio
            )
        )

        conexion.commit()

        cursor.close()
        conexion.close()

        flash(
            "Rutina asignada correctamente.",
            "success"
        )

        return redirect(
            f"/tutor/aprendices/{id_aprendiz}"
        )


    # Mostrar solamente las rutinas creadas por este tutor
    cursor.execute(
        """
        SELECT
            id_rutina,
            nombre,
            objetivo,
            nivel
        FROM rutinas
        WHERE id_tutor = %s
        ORDER BY nombre
        """,
        (id_tutor,)
    )

    rutinas = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/asignar_rutina_aprendiz.html",
        nombre=session["nombre"],
        aprendiz=aprendiz,
        rutinas=rutinas
    )

@app.route("/tutor/aprendices")
def tutor_aprendices():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            u.id_usuario,
            u.nombres,
            u.apellidos,
            u.correo,
            u.telefono,
            a.fecha_asignacion
        FROM asignaciones a
        INNER JOIN usuarios u
            ON a.id_aprendiz = u.id_usuario
        WHERE a.id_tutor = %s
        AND a.estado = 'Aceptada'
        ORDER BY u.nombres, u.apellidos
        """,
        (session["id_usuario"],)
    )

    aprendices = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/aprendices.html",
        nombre=session["nombre"],
        aprendices=aprendices
    )

@app.route("/tutor/invitar-aprendiz", methods=["GET", "POST"])
def invitar_aprendiz():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    id_tutor = session["id_usuario"]

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    mensaje = None


    if request.method == "POST":

        correo = request.form.get("correo", "").strip().lower()

        if not correo:

            cursor.close()
            conexion.close()

            flash(
                "Debes ingresar el correo del aprendiz.",
                "error"
            )

            return redirect("/tutor/invitar-aprendiz")


        # ==========================================
        # BUSCAR APRENDIZ
        # ==========================================

        cursor.execute(
            """
            SELECT
                id_usuario,
                nombres,
                apellidos
            FROM usuarios
            WHERE correo = %s
            AND rol = 'Aprendiz'
            AND estado = 'Activo'
            """,
            (correo,)
        )

        aprendiz = cursor.fetchone()


        if not aprendiz:

            mensaje = (
                "No existe un aprendiz activo "
                "con ese correo."
            )

        else:

            id_aprendiz = aprendiz["id_usuario"]


            # ==========================================
            # VERIFICAR RELACIÓN ACTUAL
            # ==========================================

            cursor.execute(
                """
                SELECT
                    id_asignacion,
                    estado
                FROM asignaciones
                WHERE id_tutor = %s
                AND id_aprendiz = %s
                ORDER BY id_asignacion DESC
                LIMIT 1
                """,
                (
                    id_tutor,
                    id_aprendiz
                )
            )

            relacion = cursor.fetchone()


            # ==========================================
            # SI YA HAY UNA RELACIÓN ACTIVA
            # ==========================================

            if relacion and relacion["estado"] == "Pendiente":

                mensaje = (
                    "Ya tienes una invitación pendiente "
                    "con este aprendiz."
                )


            elif relacion and relacion["estado"] == "Aceptada":

                mensaje = (
                    "Este aprendiz ya está vinculado contigo."
                )


            # ==========================================
            # SI FUE RECHAZADA O FINALIZADA
            # CREAR UNA NUEVA RELACIÓN
            # ==========================================

            else:

                cursor.execute(
                    """
                    INSERT INTO asignaciones
                    (
                        id_tutor,
                        id_aprendiz,
                        estado,
                        fecha_asignacion
                    )
                    VALUES
                    (
                        %s,
                        %s,
                        'Pendiente',
                        NOW()
                    )
                    """,
                    (
                        id_tutor,
                        id_aprendiz
                    )
                )

                conexion.commit()

                mensaje = "Invitación enviada correctamente."


    # ==========================================
    # LISTAR INVITACIONES / RELACIONES
    # ==========================================

    cursor.execute(
        """
        SELECT
            a.id_asignacion,
            a.estado,
            a.fecha_asignacion,
            a.fecha_finalizacion,

            u.id_usuario,
            u.nombres,
            u.apellidos,
            u.correo

        FROM asignaciones a

        INNER JOIN usuarios u
            ON a.id_aprendiz = u.id_usuario

        WHERE a.id_tutor = %s

        ORDER BY a.id_asignacion DESC
        """,
        (id_tutor,)
    )

    invitaciones = cursor.fetchall()


    cursor.close()
    conexion.close()


    return render_template(
        "tutor/invitar_aprendiz.html",
        nombre=session["nombre"],
        invitaciones=invitaciones,
        mensaje=mensaje
    )
@app.route("/tutor/historial-vinculaciones")
def historial_vinculaciones_tutor():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            a.id_asignacion,
            a.fecha_asignacion,
            a.fecha_finalizacion,

            u.id_usuario,
            u.nombres,
            u.apellidos,
            u.correo

        FROM asignaciones a

        INNER JOIN usuarios u
            ON a.id_aprendiz = u.id_usuario

        WHERE a.id_tutor = %s
        AND a.estado = 'Finalizada'

        ORDER BY
            a.fecha_finalizacion DESC,
            a.id_asignacion DESC
        """,
        (session["id_usuario"],)
    )

    historial = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/historial_vinculaciones.html",
        nombre=session["nombre"],
        historial=historial
    )

@app.route("/aprendiz/historial-tutores")
def historial_tutores_aprendiz():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            a.id_asignacion,
            a.fecha_asignacion,
            a.fecha_finalizacion,

            u.id_usuario,
            u.nombres,
            u.apellidos,
            u.correo

        FROM asignaciones a

        INNER JOIN usuarios u
            ON a.id_tutor = u.id_usuario

        WHERE a.id_aprendiz = %s
        AND a.estado = 'Finalizada'

        ORDER BY
            a.fecha_finalizacion DESC,
            a.id_asignacion DESC
        """,
        (session["id_usuario"],)
    )

    historial = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "aprendiz/historial_tutores.html",
        nombre=session["nombre"],
        historial=historial
    )


   
@app.route("/tutor/rutinas")
def tutor_rutinas():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT *
        FROM rutinas
        WHERE id_tutor = %s
        ORDER BY fecha_creacion DESC
        """,
        (session["id_usuario"],)
    )

    rutinas = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/rutinas.html",
        nombre=session["nombre"],
        rutinas=rutinas
    )




@app.route("/tutor/rutinas/nueva", methods=["GET", "POST"])
def crear_rutina():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    if request.method == "POST":

        nombre = request.form["nombre"].strip()
        descripcion = request.form.get("descripcion", "").strip()
        objetivo = request.form["objetivo"]
        nivel = request.form["nivel"]
        dias = request.form["dias"]

        conexion = obtener_conexion()
        cursor = conexion.cursor()

        cursor.execute(
            """
            INSERT INTO rutinas
            (
                id_tutor,
                nombre,
                descripcion,
                objetivo,
                nivel,
                dias_semana
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                session["id_usuario"],
                nombre,
                descripcion,
                objetivo,
                nivel,
                dias
            )
        )

        conexion.commit()
        cursor.close()
        conexion.close()

        return redirect("/tutor/rutinas")

    return render_template(
        "tutor/crear_rutina.html",
        nombre=session["nombre"]
    )

@app.route("/tutor/rutinas/<int:id_rutina>")
def detalle_rutina(id_rutina):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT *
        FROM rutinas
        WHERE id_rutina = %s
        AND id_tutor = %s
        """,
        (id_rutina, session["id_usuario"])
    )

    rutina = cursor.fetchone()

    if not rutina:
        cursor.close()
        conexion.close()
        return redirect("/tutor/rutinas")

    cursor.execute(
        """
        SELECT
            rd.id_detalle,
            rd.dia,
            rd.series,
            rd.repeticiones,
            rd.descanso,
            rd.observaciones,
            e.nombre,
            e.grupo_muscular
        FROM rutina_detalles rd
        INNER JOIN ejercicios e
            ON rd.id_ejercicio = e.id_ejercicio
        WHERE rd.id_rutina = %s
        ORDER BY FIELD(
            rd.dia,
            'Lunes',
            'Martes',
            'Miércoles',
            'Jueves',
            'Viernes',
            'Sábado',
            'Domingo'
        )
        """,
        (id_rutina,)
    )

    ejercicios = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/detalle_rutina.html",
        nombre=session["nombre"],
        rutina=rutina,
        ejercicios=ejercicios
    )

@app.route("/tutor/alimentacion")
def tutor_alimentacion():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT *
        FROM planes_alimentacion
        WHERE id_tutor = %s
        ORDER BY id_plan DESC
        """,
        (session["id_usuario"],)
    )

    planes = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/alimentacion.html",
        nombre=session["nombre"],
        planes=planes
    )
@app.route(
    "/tutor/alimentacion/<int:id_plan>/agregar-comida",
    methods=["GET", "POST"]
)
def agregar_comida_plan(id_plan):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT *
        FROM planes_alimentacion
        WHERE id_plan = %s
        AND id_tutor = %s
        """,
        (id_plan, session["id_usuario"])
    )

    plan = cursor.fetchone()

    if not plan:
        cursor.close()
        conexion.close()
        return redirect("/tutor/alimentacion")

    if request.method == "POST":

        momento = request.form["momento"]
        alimento = request.form["alimento"].strip()
        cantidad = request.form.get("cantidad", "").strip()
        calorias = request.form.get("calorias") or None

        cursor.execute(
            """
            INSERT INTO comidas
            (
                id_plan,
                momento,
                alimento,
                cantidad,
                calorias
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                id_plan,
                momento,
                alimento,
                cantidad,
                calorias
            )
        )

        conexion.commit()
        cursor.close()
        conexion.close()

        return redirect(f"/tutor/alimentacion/{id_plan}")

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/agregar_comida.html",
        nombre=session["nombre"],
        plan=plan
    )
@app.route("/tutor/alimentacion/nuevo", methods=["GET", "POST"])
def crear_plan_alimenticio():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    if request.method == "POST":

        nombre_plan = request.form["nombre"].strip()
        descripcion = request.form.get("descripcion", "").strip()
        calorias = request.form.get("calorias") or None

        conexion = obtener_conexion()
        cursor = conexion.cursor()

        cursor.execute(
            """
            INSERT INTO planes_alimentacion
            (
                id_tutor,
                nombre,
                descripcion,
                calorias
            )
            VALUES (%s, %s, %s, %s)
            """,
            (
                session["id_usuario"],
                nombre_plan,
                descripcion,
                calorias
            )
        )

        conexion.commit()
        cursor.close()
        conexion.close()

        return redirect("/tutor/alimentacion")

    return render_template(
        "tutor/crear_plan.html",
        nombre=session["nombre"]
    )


@app.route("/tutor/alimentacion/<int:id_plan>")
def detalle_plan(id_plan):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT *
        FROM planes_alimentacion
        WHERE id_plan = %s
        AND id_tutor = %s
        """,
        (id_plan, session["id_usuario"])
    )

    plan = cursor.fetchone()

    if not plan:
        cursor.close()
        conexion.close()
        return redirect("/tutor/alimentacion")

    cursor.execute(
        """
        SELECT *
        FROM comidas
        WHERE id_plan = %s
        ORDER BY FIELD(
            momento,
            'Desayuno',
            'Media Mañana',
            'Almuerzo',
            'Merienda',
            'Cena'
        )
        """,
        (id_plan,)
    )

    comidas = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/detalle_plan.html",
        nombre=session["nombre"],
        plan=plan,
        comidas=comidas
    )
    
@app.route("/tutor/progreso")
def tutor_progreso():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    id_tutor = session["id_usuario"]


    # ==========================================
    # TOTAL DE APRENDICES VINCULADOS
    # ==========================================

    cursor.execute(
        """
        SELECT COUNT(DISTINCT id_aprendiz) AS total
        FROM asignaciones
        WHERE id_tutor = %s
        AND estado = 'Aceptada'
        """,
        (id_tutor,)
    )

    total_aprendices = cursor.fetchone()["total"]


    # ==========================================
    # TOTAL DE REGISTROS DE PROGRESO
    # ==========================================

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM progreso p

        INNER JOIN asignaciones a
            ON p.id_usuario = a.id_aprendiz

        WHERE a.id_tutor = %s
        AND a.estado = 'Aceptada'
        """,
        (id_tutor,)
    )

    total_registros = cursor.fetchone()["total"]


    # ==========================================
    # APRENDICES QUE YA TIENEN PROGRESO
    # ==========================================

    cursor.execute(
        """
        SELECT COUNT(DISTINCT p.id_usuario) AS total
        FROM progreso p

        INNER JOIN asignaciones a
            ON p.id_usuario = a.id_aprendiz

        WHERE a.id_tutor = %s
        AND a.estado = 'Aceptada'
        """,
        (id_tutor,)
    )

    aprendices_con_progreso = cursor.fetchone()["total"]


    # ==========================================
    # APRENDICES SIN REGISTROS
    # ==========================================

    aprendices_sin_progreso = (
        total_aprendices - aprendices_con_progreso
    )


    # ==========================================
    # HISTORIAL DE PROGRESO
    # ==========================================

    cursor.execute(
        """
        SELECT
            p.id_progreso,
            p.id_usuario,
            p.fecha,
            p.peso,
            p.cintura,
            p.pecho,
            p.brazo,
            p.pierna,

            u.nombres,
            u.apellidos

        FROM progreso p

        INNER JOIN asignaciones a
            ON p.id_usuario = a.id_aprendiz

        INNER JOIN usuarios u
            ON p.id_usuario = u.id_usuario

        WHERE a.id_tutor = %s
        AND a.estado = 'Aceptada'

        ORDER BY
            p.fecha DESC,
            p.id_progreso DESC
        """,
        (id_tutor,)
    )

    progresos = cursor.fetchall()


    # ==========================================
    # ÚLTIMO REGISTRO RECIBIDO
    # ==========================================

    ultimo_progreso = (
        progresos[0]
        if progresos
        else None
    )


    cursor.close()
    conexion.close()


    return render_template(
        "tutor/progreso.html",

        nombre=session["nombre"],

        progresos=progresos,

        total_aprendices=total_aprendices,

        total_registros=total_registros,

        aprendices_con_progreso=aprendices_con_progreso,

        aprendices_sin_progreso=aprendices_sin_progreso,

        ultimo_progreso=ultimo_progreso
    )
    
@app.route("/tutor/perfil")
def perfil_tutor():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            id_usuario,
            nombres,
            apellidos,
            correo,
            telefono,
            foto_perfil,
            fecha_registro
        FROM usuarios
        WHERE id_usuario = %s
        AND rol = 'Tutor'
        """,
        (
            session["id_usuario"],
        )
    )

    tutor = cursor.fetchone()

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM asignaciones
        WHERE id_tutor = %s
        AND estado = 'Aceptada'
        """,
        (
            session["id_usuario"],
        )
    )

    total_aprendices = cursor.fetchone()["total"]

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM rutinas
        WHERE id_tutor = %s
        """,
        (
            session["id_usuario"],
        )
    )

    total_rutinas = cursor.fetchone()["total"]

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM planes_alimentacion
        WHERE id_tutor = %s
        """,
        (
            session["id_usuario"],
        )
    )

    total_planes = cursor.fetchone()["total"]

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM ejercicios
        WHERE id_tutor = %s
        """,
        (
            session["id_usuario"],
        )
    )

    total_ejercicios = cursor.fetchone()["total"]

    cursor.close()
    conexion.close()

    if not tutor:
        return redirect("/tutor/dashboard")

    return render_template(
        "tutor/perfil.html",
        nombre=session["nombre"],
        tutor=tutor,
        total_aprendices=total_aprendices,
        total_rutinas=total_rutinas,
        total_planes=total_planes,
        total_ejercicios=total_ejercicios
    )
@app.route("/tutor/ejercicios")
def tutor_ejercicios():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT *
        FROM ejercicios
        WHERE id_tutor = %s
        ORDER BY id_ejercicio DESC
        """,
        (session["id_usuario"],)
    )

    ejercicios = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/ejercicios.html",
        nombre=session["nombre"],
        ejercicios=ejercicios
    )

@app.route('/tutor/ejercicios/nuevo', methods=['GET', 'POST'])
def crear_ejercicio():

    if not usuario_conectado():
        return redirect('/login')

    if not es_tutor():
        return redirect('/')

    if request.method == "POST":

        nombre = request.form["nombre"]
        grupo = request.form["grupo_muscular"]
        dificultad = request.form["dificultad"]
        equipo = request.form["equipo"]
        descripcion = request.form["descripcion"]
        video = request.form["video"]
        archivo_imagen = request.files.get("imagen")
        nombre_imagen = None

        if archivo_imagen and archivo_imagen.filename:
            nombre_imagen = guardar_imagen_ejercicio(archivo_imagen)
            if not nombre_imagen:
                flash("La imagen debe ser PNG, JPG, JPEG o WEBP.", "error")
                return render_template(
                    "tutor/crear_ejercicio.html",
                    nombre=session["nombre"]
                )

        conexion = obtener_conexion()
        cursor = conexion.cursor()

        cursor.execute(
            """
            INSERT INTO ejercicios
            (
                id_tutor,
                nombre,
                grupo_muscular,
                dificultad,
                equipo,
                descripcion,
                video,
                imagen
            )
            VALUES
            (
                %s,%s,%s,%s,%s,%s,%s,%s
            )
            """,
            (
                session["id_usuario"],
                nombre,
                grupo,
                dificultad,
                equipo,
                descripcion,
                video,
                nombre_imagen
            )
        )

        try:
            conexion.commit()
        except Exception:
            eliminar_imagen_ejercicio(nombre_imagen)
            raise

        cursor.close()
        conexion.close()

        flash("Ejercicio creado correctamente.", "success")
        return redirect("/tutor/ejercicios")

    return render_template(
        "tutor/crear_ejercicio.html",
        nombre=session["nombre"]
    )

@app.route("/tutor/perfil/editar", methods=["GET", "POST"])
def editar_perfil_tutor():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    id_usuario = session["id_usuario"]

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            id_usuario,
            nombres,
            apellidos,
            correo,
            telefono,
            foto_perfil
        FROM usuarios
        WHERE id_usuario = %s
        AND rol = 'Tutor'
        """,
        (id_usuario,)
    )

    tutor = cursor.fetchone()

    if not tutor:
        cursor.close()
        conexion.close()
        return redirect("/tutor/dashboard")


    if request.method == "POST":

        nombres = request.form.get("nombres", "").strip()
        apellidos = request.form.get("apellidos", "").strip()
        telefono = request.form.get("telefono", "").strip()

        if not nombres or not apellidos:

            cursor.close()
            conexion.close()

            flash(
                "El nombre y los apellidos son obligatorios.",
                "error"
            )

            return redirect("/tutor/perfil/editar")


        foto_anterior = tutor.get("foto_perfil")
        nueva_foto = foto_anterior
        imagen_guardada = None

        archivo_foto = request.files.get("foto_perfil")


        if archivo_foto and archivo_foto.filename:

            imagen_guardada = guardar_imagen_perfil(
                archivo_foto
            )

            if not imagen_guardada:

                cursor.close()
                conexion.close()

                flash(
                    "La imagen debe ser PNG, JPG, JPEG o WEBP.",
                    "error"
                )

                return redirect("/tutor/perfil/editar")

            nueva_foto = imagen_guardada


        cursor.execute(
            """
            UPDATE usuarios
            SET
                nombres = %s,
                apellidos = %s,
                telefono = %s,
                foto_perfil = %s
            WHERE id_usuario = %s
            AND rol = 'Tutor'
            """,
            (
                nombres,
                apellidos,
                telefono or None,
                nueva_foto,
                id_usuario
            )
        )


        try:

            conexion.commit()

        except Exception:

            if imagen_guardada:
                eliminar_imagen_perfil(
                    imagen_guardada
                )

            cursor.close()
            conexion.close()

            raise


        cursor.close()
        conexion.close()


        if imagen_guardada and foto_anterior:

            eliminar_imagen_perfil(
                foto_anterior
            )


        session["nombre"] = nombres


        flash(
            "Perfil actualizado correctamente.",
            "success"
        )

        return redirect("/tutor/perfil")


    cursor.close()
    conexion.close()

    return render_template(
        "tutor/editar_perfil.html",
        nombre=session["nombre"],
        tutor=tutor
    )
    
@app.route(
    "/tutor/aprendices/<int:id_aprendiz>/finalizar-vinculo",
    methods=["POST"]
)
def finalizar_vinculo_tutor(id_aprendiz):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    id_tutor = session["id_usuario"]

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)


    # ==========================================
    # COMPROBAR RELACIÓN ACTIVA
    # ==========================================

    cursor.execute(
        """
        SELECT id_asignacion
        FROM asignaciones
        WHERE id_tutor = %s
        AND id_aprendiz = %s
        AND estado = 'Aceptada'
        ORDER BY id_asignacion DESC
        LIMIT 1
        """,
        (
            id_tutor,
            id_aprendiz
        )
    )

    relacion = cursor.fetchone()


    if not relacion:

        cursor.close()
        conexion.close()

        flash(
            "No existe una vinculación activa con este aprendiz.",
            "error"
        )

        return redirect("/tutor/aprendices")


    # ==========================================
    # FINALIZAR RUTINAS ACTIVAS DE ESTE TUTOR
    # ==========================================

    cursor.execute(
        """
        UPDATE asignaciones_rutina ar

        INNER JOIN rutinas r
            ON ar.id_rutina = r.id_rutina

        SET ar.estado = 'Finalizada'

        WHERE ar.id_aprendiz = %s
        AND r.id_tutor = %s
        AND ar.estado = 'Activa'
        """,
        (
            id_aprendiz,
            id_tutor
        )
    )


    # ==========================================
    # FINALIZAR PLANES ACTIVOS DE ESTE TUTOR
    # ==========================================

    cursor.execute(
        """
        UPDATE asignaciones_plan ap

        INNER JOIN planes_alimentacion p
            ON ap.id_plan = p.id_plan

        SET ap.estado = 'Finalizado'

        WHERE ap.id_aprendiz = %s
        AND p.id_tutor = %s
        AND ap.estado = 'Activo'
        """,
        (
            id_aprendiz,
            id_tutor
        )
    )


    # ==========================================
    # FINALIZAR VÍNCULO
    # ==========================================

    cursor.execute(
        """
        UPDATE asignaciones
        SET
            estado = 'Finalizada',
            fecha_finalizacion = NOW()
        WHERE id_asignacion = %s
        AND id_tutor = %s
        AND id_aprendiz = %s
        AND estado = 'Aceptada'
        """,
        (
            relacion["id_asignacion"],
            id_tutor,
            id_aprendiz
        )
    )

    conexion.commit()

    cursor.close()
    conexion.close()


    flash(
        "La vinculación con el aprendiz fue finalizada correctamente.",
        "success"
    )

    return redirect("/tutor/aprendices")

@app.route(
    "/aprendiz/tutor/finalizar-vinculo",
    methods=["POST"]
)
def finalizar_vinculo_aprendiz():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    id_aprendiz = session["id_usuario"]

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)


    # ==========================================
    # BUSCAR TUTOR ACTUAL
    # ==========================================

    cursor.execute(
        """
        SELECT
            id_asignacion,
            id_tutor
        FROM asignaciones
        WHERE id_aprendiz = %s
        AND estado = 'Aceptada'
        ORDER BY id_asignacion DESC
        LIMIT 1
        """,
        (id_aprendiz,)
    )

    relacion = cursor.fetchone()


    if not relacion:

        cursor.close()
        conexion.close()

        flash(
            "Actualmente no tienes un tutor vinculado.",
            "error"
        )

        return redirect("/aprendiz/tutor")


    id_tutor = relacion["id_tutor"]


    # ==========================================
    # FINALIZAR RUTINAS ACTIVAS
    # ==========================================

    cursor.execute(
        """
        UPDATE asignaciones_rutina ar

        INNER JOIN rutinas r
            ON ar.id_rutina = r.id_rutina

        SET ar.estado = 'Finalizada'

        WHERE ar.id_aprendiz = %s
        AND r.id_tutor = %s
        AND ar.estado = 'Activa'
        """,
        (
            id_aprendiz,
            id_tutor
        )
    )


    # ==========================================
    # FINALIZAR PLANES ACTIVOS
    # ==========================================

    cursor.execute(
        """
        UPDATE asignaciones_plan ap

        INNER JOIN planes_alimentacion p
            ON ap.id_plan = p.id_plan

        SET ap.estado = 'Finalizado'

        WHERE ap.id_aprendiz = %s
        AND p.id_tutor = %s
        AND ap.estado = 'Activo'
        """,
        (
            id_aprendiz,
            id_tutor
        )
    )


    # ==========================================
    # FINALIZAR RELACIÓN
    # ==========================================

    cursor.execute(
        """
        UPDATE asignaciones
        SET
            estado = 'Finalizada',
            fecha_finalizacion = NOW()
        WHERE id_asignacion = %s
        AND id_aprendiz = %s
        AND estado = 'Aceptada'
        """,
        (
            relacion["id_asignacion"],
            id_aprendiz
        )
    )

    conexion.commit()

    cursor.close()
    conexion.close()


    flash(
        "La vinculación con tu tutor fue finalizada correctamente.",
        "success"
    )

    return redirect("/aprendiz/tutor")

@app.route("/tutor/maquinas")
def tutor_maquinas():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()

    cursor = conexion.cursor(
        dictionary=True,
        buffered=True
    )

    cursor.execute(
        """
        SELECT *
        FROM maquinas
        WHERE id_tutor = %s
        ORDER BY id_maquina DESC
        """,
        (session["id_usuario"],)
    )

    maquinas = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/maquinas.html",
        nombre=session["nombre"],
        maquinas=maquinas
    )

@app.route("/tutor/maquinas/nueva", methods=["GET", "POST"])
def crear_maquina():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    if request.method == "POST":

        nombre = request.form["nombre"].strip()
        tipo = request.form["tipo"]
        grupo_muscular = request.form.get("grupo_muscular", "").strip()
        descripcion = request.form.get("descripcion", "").strip()

        archivo_imagen = request.files.get("imagen")
        nombre_imagen = None

        if archivo_imagen and archivo_imagen.filename:

            nombre_imagen = guardar_imagen_maquina(
                archivo_imagen
            )

            if not nombre_imagen:

                flash(
                    "La imagen debe ser PNG, JPG, JPEG o WEBP.",
                    "error"
                )

                return render_template(
                    "tutor/crear_maquina.html",
                    nombre=session["nombre"]
                )

        conexion = obtener_conexion()
        cursor = conexion.cursor()

        cursor.execute(
            """
            INSERT INTO maquinas
            (
                id_tutor,
                nombre,
                tipo,
                grupo_muscular,
                descripcion,
                imagen
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                session["id_usuario"],
                nombre,
                tipo,
                grupo_muscular,
                descripcion,
                nombre_imagen
            )
        )

        conexion.commit()

        cursor.close()
        conexion.close()

        flash(
            "Máquina registrada correctamente.",
            "success"
        )

        return redirect("/tutor/maquinas")

    return render_template(
        "tutor/crear_maquina.html",
        nombre=session["nombre"]
    )

@app.route("/tutor/mensajes")
def tutor_mensajes():

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            u.id_usuario,
            u.nombres,
            u.apellidos,
            u.correo
        FROM asignaciones a
        INNER JOIN usuarios u
            ON a.id_aprendiz = u.id_usuario
        WHERE a.id_tutor = %s
        AND a.estado = 'Aceptada'
        ORDER BY u.nombres
        """,
        (session["id_usuario"],)
    )

    conversaciones = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/mensajes.html",
        nombre=session["nombre"],
        conversaciones=conversaciones
    )





# ==================================================
# NOTIFICACIONES
# ==================================================

@app.route("/notificaciones")
def notificaciones():

    if not usuario_conectado():
        return redirect("/login")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            m.id_mensaje,
            m.id_remitente,
            m.contenido,
            m.fecha_envio,
            u.nombres,
            u.apellidos
        FROM mensajes m
        INNER JOIN usuarios u
            ON m.id_remitente = u.id_usuario
        WHERE m.id_destinatario = %s
        AND m.leido = FALSE
        ORDER BY m.fecha_envio DESC
        """,
        (session["id_usuario"],)
    )

    notificaciones = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template(
        "notificaciones.html",
        nombre=session["nombre"],
        notificaciones=notificaciones
    )
    
@app.route(
    "/aprendiz/perfil/editar",
    methods=["GET", "POST"]
)
def editar_perfil_aprendiz():

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    id_usuario = session["id_usuario"]

    conexion = obtener_conexion()

    cursor = conexion.cursor(
        dictionary=True,
        buffered=True
    )

    cursor.execute(
        """
        SELECT
            id_usuario,
            nombres,
            apellidos,
            correo,
            telefono,
            foto_perfil
        FROM usuarios
        WHERE id_usuario = %s
        """,
        (id_usuario,)
    )

    usuario = cursor.fetchone()

    if not usuario:

        cursor.close()
        conexion.close()

        session.clear()

        return redirect("/login")

    if request.method == "POST":

        nombres = request.form.get(
            "nombres",
            ""
        ).strip()

        apellidos = request.form.get(
            "apellidos",
            ""
        ).strip()

        telefono = request.form.get(
            "telefono",
            ""
        ).strip()

        edad = request.form.get("edad") or None
        sexo = request.form.get("sexo") or None
        estatura = request.form.get("estatura") or None
        peso_actual = request.form.get("peso_actual") or None
        peso_objetivo = request.form.get("peso_objetivo") or None
        nivel = request.form.get("nivel") or None
        objetivo = request.form.get("objetivo") or None

        if not nombres or not apellidos:

            cursor.close()
            conexion.close()

            flash(
                "Nombres y apellidos son obligatorios.",
                "error"
            )

            return redirect(
                "/aprendiz/perfil/editar"
            )

        foto_anterior = usuario["foto_perfil"]

        nueva_foto = foto_anterior

        archivo_foto = request.files.get(
            "foto_perfil"
        )

        foto_guardada = None

        if archivo_foto and archivo_foto.filename:

            foto_guardada = guardar_imagen_perfil(
                archivo_foto
            )

            if not foto_guardada:

                cursor.close()
                conexion.close()

                flash(
                    "La imagen debe ser PNG, JPG, JPEG o WEBP.",
                    "error"
                )

                return redirect(
                    "/aprendiz/perfil/editar"
                )

            nueva_foto = foto_guardada

        try:

            cursor.execute(
                """
                UPDATE usuarios
                SET
                    nombres = %s,
                    apellidos = %s,
                    telefono = %s,
                    foto_perfil = %s
                WHERE id_usuario = %s
                """,
                (
                    nombres,
                    apellidos,
                    telefono or None,
                    nueva_foto,
                    id_usuario
                )
            )

            cursor.execute(
                """
                SELECT id_perfil
                FROM perfil_fisico
                WHERE id_usuario = %s
                """,
                (id_usuario,)
            )

            perfil_existente = cursor.fetchone()

            if perfil_existente:

                cursor.execute(
                    """
                    UPDATE perfil_fisico
                    SET
                        edad = %s,
                        sexo = %s,
                        estatura = %s,
                        peso_actual = %s,
                        peso_objetivo = %s,
                        nivel = %s,
                        objetivo = %s
                    WHERE id_usuario = %s
                    """,
                    (
                        edad,
                        sexo,
                        estatura,
                        peso_actual,
                        peso_objetivo,
                        nivel,
                        objetivo,
                        id_usuario
                    )
                )

            else:

                cursor.execute(
                    """
                    INSERT INTO perfil_fisico
                    (
                        id_usuario,
                        edad,
                        sexo,
                        estatura,
                        peso_actual,
                        peso_objetivo,
                        nivel,
                        objetivo
                    )
                    VALUES (
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s
                    )
                    """,
                    (
                        id_usuario,
                        edad,
                        sexo,
                        estatura,
                        peso_actual,
                        peso_objetivo,
                        nivel,
                        objetivo
                    )
                )

            conexion.commit()

        except Exception:

            conexion.rollback()

            if foto_guardada:
                eliminar_imagen_perfil(
                    foto_guardada
                )

            cursor.close()
            conexion.close()

            raise

        if (
            foto_guardada
            and foto_anterior
            and foto_guardada != foto_anterior
        ):

            eliminar_imagen_perfil(
                foto_anterior
            )

        session["nombre"] = nombres

        cursor.close()
        conexion.close()

        flash(
            "Perfil actualizado correctamente.",
            "success"
        )

        return redirect(
            "/aprendiz/perfil"
        )

    cursor.execute(
        """
        SELECT *
        FROM perfil_fisico
        WHERE id_usuario = %s
        """,
        (id_usuario,)
    )

    perfil_fisico = cursor.fetchone()

    cursor.close()
    conexion.close()

    return render_template(
        "aprendiz/editar_perfil.html",
        nombre=session["nombre"],
        usuario=usuario,
        perfil_fisico=perfil_fisico
    )    
    
def enviar_correo_contacto(nombre, correo, contenido):

    if not CORREO_EMISOR or not PASSWORD_CORREO:
        raise ValueError("Falta configurar el correo de FuerzaX")

    mensaje = EmailMessage()

    mensaje["Subject"] = "Nuevo mensaje de contacto | FuerzaX"
    mensaje["From"] = CORREO_EMISOR
    mensaje["To"] = CORREO_EMISOR

    mensaje.set_content(
        f"""
Nuevo mensaje recibido desde FuerzaX.

Nombre:
{nombre}

Correo:
{correo}

Mensaje:
{contenido}
"""
    )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as servidor:

        servidor.login(
            CORREO_EMISOR,
            PASSWORD_CORREO
        )

        servidor.send_message(mensaje)
           
@app.route("/tutor/ejercicios/<int:id_ejercicio>/eliminar", methods=["POST"])
def eliminar_ejercicio(id_ejercicio):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT imagen
        FROM ejercicios
        WHERE id_ejercicio = %s
        AND id_tutor = %s
        """,
        (id_ejercicio, session["id_usuario"])
    )
    ejercicio = cursor.fetchone()

    if not ejercicio:
        cursor.close()
        conexion.close()
        return redirect("/tutor/ejercicios")

    cursor.execute(
        """
        DELETE FROM ejercicios
        WHERE id_ejercicio = %s
        AND id_tutor = %s
        """,
        (
            id_ejercicio,
            session["id_usuario"]
        )
    )

    conexion.commit()
    cursor.close()
    conexion.close()

    eliminar_imagen_ejercicio(ejercicio.get("imagen"))
    flash("Ejercicio eliminado correctamente.", "success")

    return redirect("/tutor/ejercicios")

@app.route(
    "/tutor/ejercicios/<int:id_ejercicio>/editar",
    methods=["GET", "POST"]
)
def editar_ejercicio(id_ejercicio):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT *
        FROM ejercicios
        WHERE id_ejercicio = %s
        AND id_tutor = %s
        """,
        (id_ejercicio, session["id_usuario"])
    )

    ejercicio = cursor.fetchone()

    if not ejercicio:
        cursor.close()
        conexion.close()
        return redirect("/tutor/ejercicios")

    if request.method == "POST":

        archivo_imagen = request.files.get("imagen")
        nueva_imagen = ejercicio.get("imagen")
        imagen_guardada = None

        if archivo_imagen and archivo_imagen.filename:
            imagen_guardada = guardar_imagen_ejercicio(archivo_imagen)
            if not imagen_guardada:
                flash("La imagen debe ser PNG, JPG, JPEG o WEBP.", "error")
                cursor.close()
                conexion.close()
                return render_template(
                    "tutor/editar_ejercicio.html",
                    nombre=session["nombre"],
                    ejercicio=ejercicio
                )
            nueva_imagen = imagen_guardada

        cursor.execute(
            """
            UPDATE ejercicios
            SET nombre = %s,
                grupo_muscular = %s,
                dificultad = %s,
                equipo = %s,
                descripcion = %s,
                video = %s,
                imagen = %s
            WHERE id_ejercicio = %s
            AND id_tutor = %s
            """,
            (
                request.form["nombre"],
                request.form["grupo_muscular"],
                request.form["dificultad"],
                request.form.get("equipo"),
                request.form.get("descripcion"),
                request.form.get("video"),
                nueva_imagen,
                id_ejercicio,
                session["id_usuario"]
            )
        )

        try:
            conexion.commit()
        except Exception:
            eliminar_imagen_ejercicio(imagen_guardada)
            raise
        cursor.close()
        conexion.close()

        if imagen_guardada:
            eliminar_imagen_ejercicio(ejercicio.get("imagen"))

        flash("Ejercicio actualizado correctamente.", "success")
        return redirect("/tutor/ejercicios")

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/editar_ejercicio.html",
        nombre=session["nombre"],
        ejercicio=ejercicio
    )
@app.route("/tutor/ejercicios/<int:id_ejercicio>")
def detalle_ejercicio(id_ejercicio):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()

    cursor = conexion.cursor(dictionary=True)

    cursor.execute("""

        SELECT *

        FROM ejercicios

        WHERE id_ejercicio=%s

        AND id_tutor=%s

    """,(id_ejercicio,session["id_usuario"]))

    ejercicio=cursor.fetchone()

    cursor.close()

    conexion.close()

    if not ejercicio:

        return redirect("/tutor/ejercicios")

    return render_template(

        "tutor/detalle_ejercicio.html",

        nombre=session["nombre"],

        ejercicio=ejercicio

    )
    
@app.route(
    "/tutor/rutinas/<int:id_rutina>/ejercicios/<int:id_detalle>/eliminar",
    methods=["POST"]
)
def eliminar_ejercicio_rutina(id_rutina, id_detalle):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor()

    cursor.execute(
        """
        DELETE rd
        FROM rutina_detalles rd
        INNER JOIN rutinas r
            ON rd.id_rutina = r.id_rutina
        WHERE rd.id_detalle = %s
        AND rd.id_rutina = %s
        AND r.id_tutor = %s
        """,
        (
            id_detalle,
            id_rutina,
            session["id_usuario"]
        )
    )

    conexion.commit()
    cursor.close()
    conexion.close()

    return redirect(f"/tutor/rutinas/{id_rutina}")

@app.route(
    "/tutor/rutinas/<int:id_rutina>/editar",
    methods=["GET", "POST"]
)
def editar_rutina(id_rutina):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT *
        FROM rutinas
        WHERE id_rutina = %s
        AND id_tutor = %s
        """,
        (id_rutina, session["id_usuario"])
    )

    rutina = cursor.fetchone()

    if not rutina:
        cursor.close()
        conexion.close()
        return redirect("/tutor/rutinas")

    if request.method == "POST":

        cursor.execute(
            """
            UPDATE rutinas
            SET nombre = %s,
                descripcion = %s,
                objetivo = %s,
                nivel = %s,
                dias_semana = %s
            WHERE id_rutina = %s
            AND id_tutor = %s
            """,
            (
                request.form["nombre"],
                request.form.get("descripcion"),
                request.form["objetivo"],
                request.form["nivel"],
                request.form["dias"],
                id_rutina,
                session["id_usuario"]
            )
        )

        conexion.commit()
        cursor.close()
        conexion.close()

        return redirect(f"/tutor/rutinas/{id_rutina}")

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/editar_rutina.html",
        nombre=session["nombre"],
        rutina=rutina
    )
@app.route(
    "/tutor/rutinas/<int:id_rutina>/eliminar",
    methods=["POST"]
)
def eliminar_rutina(id_rutina):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)


    # ==========================================
    # VERIFICAR QUE LA RUTINA SEA DEL TUTOR
    # ==========================================

    cursor.execute(
        """
        SELECT id_rutina, nombre
        FROM rutinas
        WHERE id_rutina = %s
        AND id_tutor = %s
        """,
        (
            id_rutina,
            session["id_usuario"]
        )
    )

    rutina = cursor.fetchone()


    if not rutina:

        cursor.close()
        conexion.close()

        flash(
            "La rutina no existe o no tienes permiso para eliminarla.",
            "error"
        )

        return redirect("/tutor/rutinas")


    # ==========================================
    # VERIFICAR HISTORIAL DE ASIGNACIONES
    # ==========================================

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM asignaciones_rutina
        WHERE id_rutina = %s
        """,
        (id_rutina,)
    )

    total_asignaciones = cursor.fetchone()["total"]


    if total_asignaciones > 0:

        cursor.close()
        conexion.close()

        flash(
            "No puedes eliminar esta rutina porque tiene historial de asignaciones a aprendices.",
            "error"
        )

        return redirect(
            f"/tutor/rutinas/{id_rutina}"
        )


    # ==========================================
    # ELIMINAR RUTINA
    # ==========================================

    cursor.execute(
        """
        DELETE FROM rutinas
        WHERE id_rutina = %s
        AND id_tutor = %s
        """,
        (
            id_rutina,
            session["id_usuario"]
        )
    )

    conexion.commit()

    cursor.close()
    conexion.close()


    flash(
        "Rutina eliminada correctamente.",
        "success"
    )

    return redirect("/tutor/rutinas")
@app.route(
    "/tutor/alimentacion/<int:id_plan>/comidas/<int:id_comida>/eliminar",
    methods=["POST"]
)
def eliminar_comida(id_plan, id_comida):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor()

    cursor.execute(
        """
        DELETE c
        FROM comidas c
        INNER JOIN planes_alimentacion p
            ON c.id_plan = p.id_plan
        WHERE c.id_comida = %s
        AND c.id_plan = %s
        AND p.id_tutor = %s
        """,
        (
            id_comida,
            id_plan,
            session["id_usuario"]
        )
    )

    conexion.commit()
    cursor.close()
    conexion.close()

    return redirect(f"/tutor/alimentacion/{id_plan}")

@app.route(
    "/tutor/alimentacion/<int:id_plan>/editar",
    methods=["GET", "POST"]
)
def editar_plan(id_plan):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT *
        FROM planes_alimentacion
        WHERE id_plan = %s
        AND id_tutor = %s
        """,
        (id_plan, session["id_usuario"])
    )

    plan = cursor.fetchone()

    if not plan:
        cursor.close()
        conexion.close()
        return redirect("/tutor/alimentacion")

    if request.method == "POST":

        nombre = request.form["nombre"].strip()
        descripcion = request.form.get("descripcion", "").strip()
        calorias = request.form.get("calorias") or None

        cursor.execute(
            """
            UPDATE planes_alimentacion
            SET nombre = %s,
                descripcion = %s,
                calorias = %s
            WHERE id_plan = %s
            AND id_tutor = %s
            """,
            (
                nombre,
                descripcion,
                calorias,
                id_plan,
                session["id_usuario"]
            )
        )

        conexion.commit()
        cursor.close()
        conexion.close()

        return redirect(f"/tutor/alimentacion/{id_plan}")

    cursor.close()
    conexion.close()

    return render_template(
        "tutor/editar_plan.html",
        nombre=session["nombre"],
        plan=plan
    )
    
@app.route(
    "/tutor/alimentacion/<int:id_plan>/eliminar",
    methods=["POST"]
)
def eliminar_plan(id_plan):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)


    # ==========================================
    # VERIFICAR QUE EL PLAN SEA DEL TUTOR
    # ==========================================

    cursor.execute(
        """
        SELECT id_plan, nombre
        FROM planes_alimentacion
        WHERE id_plan = %s
        AND id_tutor = %s
        """,
        (
            id_plan,
            session["id_usuario"]
        )
    )

    plan = cursor.fetchone()


    if not plan:

        cursor.close()
        conexion.close()

        flash(
            "El plan no existe o no tienes permiso para eliminarlo.",
            "error"
        )

        return redirect("/tutor/alimentacion")


    # ==========================================
    # VERIFICAR HISTORIAL DE ASIGNACIONES
    # ==========================================

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM asignaciones_plan
        WHERE id_plan = %s
        """,
        (id_plan,)
    )

    total_asignaciones = cursor.fetchone()["total"]


    if total_asignaciones > 0:

        cursor.close()
        conexion.close()

        flash(
            "No puedes eliminar este plan porque tiene historial de asignaciones a aprendices.",
            "error"
        )

        return redirect(
            f"/tutor/alimentacion/{id_plan}"
        )


    # ==========================================
    # ELIMINAR PLAN
    # ==========================================

    cursor.execute(
        """
        DELETE FROM planes_alimentacion
        WHERE id_plan = %s
        AND id_tutor = %s
        """,
        (
            id_plan,
            session["id_usuario"]
        )
    )

    conexion.commit()

    cursor.close()
    conexion.close()


    flash(
        "Plan eliminado correctamente.",
        "success"
    )

    return redirect("/tutor/alimentacion")
@app.route(
    "/tutor/rutinas/<int:id_rutina>/ejercicios/<int:id_detalle>/editar",
    methods=["GET", "POST"]
)
def editar_ejercicio_rutina(id_rutina, id_detalle):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    # Verificar que el detalle pertenece a una rutina del tutor
    cursor.execute(
        """
        SELECT
            rd.id_detalle,
            rd.id_rutina,
            rd.id_ejercicio,
            rd.dia,
            rd.series,
            rd.repeticiones,
            rd.descanso,
            rd.observaciones,
            e.nombre AS nombre_ejercicio
        FROM rutina_detalles rd

        INNER JOIN rutinas r
            ON rd.id_rutina = r.id_rutina

        INNER JOIN ejercicios e
            ON rd.id_ejercicio = e.id_ejercicio

        WHERE rd.id_detalle = %s
        AND rd.id_rutina = %s
        AND r.id_tutor = %s
        """,
        (
            id_detalle,
            id_rutina,
            session["id_usuario"]
        )
    )

    detalle = cursor.fetchone()

    if not detalle:

        cursor.close()
        conexion.close()

        return redirect(
            f"/tutor/rutinas/{id_rutina}"
        )


    if request.method == "POST":

        dia = request.form["dia"]

        series = request.form["series"]

        repeticiones = request.form["repeticiones"]

        descanso = request.form.get(
            "descanso",
            ""
        ).strip() or None

        observaciones = request.form.get(
            "observaciones",
            ""
        ).strip() or None


        cursor.execute(
            """
            UPDATE rutina_detalles

            SET dia = %s,
                series = %s,
                repeticiones = %s,
                descanso = %s,
                observaciones = %s

            WHERE id_detalle = %s
            AND id_rutina = %s
            """,
            (
                dia,
                series,
                repeticiones,
                descanso,
                observaciones,
                id_detalle,
                id_rutina
            )
        )

        conexion.commit()

        cursor.close()
        conexion.close()

        flash(
            "Ejercicio de la rutina actualizado correctamente.",
            "success"
        )

        return redirect(
            f"/tutor/rutinas/{id_rutina}"
        )


    cursor.close()
    conexion.close()

    return render_template(
        "tutor/editar_ejercicio_rutina.html",
        nombre=session["nombre"],
        detalle=detalle,
        id_rutina=id_rutina
    )
    
@app.route(
    "/tutor/rutinas/<int:id_rutina>/agregar-ejercicio",
    methods=["GET", "POST"]
)
def agregar_ejercicio_rutina(id_rutina):

    if not usuario_conectado():
        return redirect("/login")

    if not es_tutor():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    # ==========================================
    # VERIFICAR QUE LA RUTINA SEA DEL TUTOR
    # ==========================================

    cursor.execute(
        """
        SELECT
            id_rutina,
            nombre
        FROM rutinas
        WHERE id_rutina = %s
        AND id_tutor = %s
        """,
        (
            id_rutina,
            session["id_usuario"]
        )
    )

    rutina = cursor.fetchone()

    if not rutina:

        cursor.close()
        conexion.close()

        flash(
            "La rutina no existe o no tienes permiso para modificarla.",
            "error"
        )

        return redirect("/tutor/rutinas")


    # ==========================================
    # AGREGAR EJERCICIO
    # ==========================================

    if request.method == "POST":

        id_ejercicio = request.form.get("id_ejercicio")

        dia = request.form.get("dia")

        series = request.form.get("series")

        repeticiones = request.form.get("repeticiones")

        descanso = request.form.get(
            "descanso",
            ""
        ).strip() or None

        observaciones = request.form.get(
            "observaciones",
            ""
        ).strip() or None


        # ======================================
        # VALIDAR DATOS OBLIGATORIOS
        # ======================================

        if (
            not id_ejercicio
            or not dia
            or not series
            or not repeticiones
        ):

            cursor.close()
            conexion.close()

            flash(
                "Completa los campos obligatorios.",
                "error"
            )

            return redirect(
                f"/tutor/rutinas/{id_rutina}/agregar-ejercicio"
            )


        # ======================================
        # VERIFICAR QUE EL EJERCICIO
        # PERTENEZCA AL TUTOR
        # ======================================

        cursor.execute(
            """
            SELECT
                id_ejercicio,
                nombre
            FROM ejercicios
            WHERE id_ejercicio = %s
            AND id_tutor = %s
            """,
            (
                id_ejercicio,
                session["id_usuario"]
            )
        )

        ejercicio = cursor.fetchone()

        if not ejercicio:

            cursor.close()
            conexion.close()

            flash(
                "El ejercicio seleccionado no es válido.",
                "error"
            )

            return redirect(
                f"/tutor/rutinas/{id_rutina}/agregar-ejercicio"
            )


        # ======================================
        # AGREGAR EJERCICIO A LA RUTINA
        # ======================================

        cursor.execute(
            """
            INSERT INTO rutina_detalles
            (
                id_rutina,
                id_ejercicio,
                dia,
                series,
                repeticiones,
                descanso,
                observaciones
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                id_rutina,
                id_ejercicio,
                dia,
                series,
                repeticiones,
                descanso,
                observaciones
            )
        )

        conexion.commit()

        cursor.close()
        conexion.close()

        flash(
            "Ejercicio agregado correctamente a la rutina.",
            "success"
        )

        return redirect(
            f"/tutor/rutinas/{id_rutina}"
        )



    # ==========================================
    # MOSTRAR SOLO EJERCICIOS DEL TUTOR
    # ==========================================

    cursor.execute(
        """
        SELECT
            id_ejercicio,
            nombre,
            grupo_muscular,
            dificultad
        FROM ejercicios
        WHERE id_tutor = %s
        ORDER BY nombre
        """,
        (session["id_usuario"],)
    )

    ejercicios = cursor.fetchall()

    cursor.close()
    conexion.close()


    return render_template(
        "tutor/agregar_ejercicio_rutina.html",
        nombre=session["nombre"],
        rutina=rutina,
        id_rutina=id_rutina,
        ejercicios=ejercicios
    )
    
    
@app.route(
    "/aprendiz/progreso/<int:id_progreso>/editar",
    methods=["GET", "POST"]
)
def editar_progreso(id_progreso):

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    # Verificar que el registro pertenece al aprendiz
    cursor.execute(
        """
        SELECT *
        FROM progreso
        WHERE id_progreso = %s
        AND id_usuario = %s
        """,
        (
            id_progreso,
            session["id_usuario"]
        )
    )

    progreso = cursor.fetchone()

    if not progreso:

        cursor.close()
        conexion.close()

        flash(
            "El registro no existe o no tienes permiso para modificarlo.",
            "error"
        )

        return redirect("/aprendiz/progreso")


    if request.method == "POST":

        fecha = request.form["fecha"]

        peso = request.form.get("peso") or None
        cintura = request.form.get("cintura") or None
        pecho = request.form.get("pecho") or None
        brazo = request.form.get("brazo") or None
        pierna = request.form.get("pierna") or None


        cursor.execute(
            """
            UPDATE progreso
            SET
                fecha = %s,
                peso = %s,
                cintura = %s,
                pecho = %s,
                brazo = %s,
                pierna = %s
            WHERE id_progreso = %s
            AND id_usuario = %s
            """,
            (
                fecha,
                peso,
                cintura,
                pecho,
                brazo,
                pierna,
                id_progreso,
                session["id_usuario"]
            )
        )

        conexion.commit()

        cursor.close()
        conexion.close()

        flash(
            "Registro de progreso actualizado correctamente.",
            "success"
        )

        return redirect("/aprendiz/progreso")


    cursor.close()
    conexion.close()

    return render_template(
        "aprendiz/editar_progreso.html",
        nombre=session["nombre"],
        progreso=progreso
    )
@app.route(
    "/aprendiz/progreso/<int:id_progreso>/eliminar",
    methods=["POST"]
)
def eliminar_progreso(id_progreso):

    if not usuario_conectado():
        return redirect("/login")

    if not es_aprendiz():
        return redirect("/")

    conexion = obtener_conexion()
    cursor = conexion.cursor()

    cursor.execute(
        """
        DELETE FROM progreso
        WHERE id_progreso = %s
        AND id_usuario = %s
        """,
        (
            id_progreso,
            session["id_usuario"]
        )
    )

    conexion.commit()

    eliminado = cursor.rowcount

    cursor.close()
    conexion.close()


    if eliminado:

        flash(
            "Registro eliminado correctamente.",
            "success"
        )

    else:

        flash(
            "No se pudo eliminar el registro.",
            "error"
        )


    return redirect("/aprendiz/progreso")
@app.route("/restablecer-password/<token>", methods=["GET", "POST"])
def restablecer_password(token):

    try:
        datos = serializador.loads(
            token,
            salt="recuperar-password",
            max_age=900
        )

        correo = datos["correo"]
        fecha_token = datos["fecha"]

    except SignatureExpired:
        flash(
            "El enlace de recuperación ha vencido.",
            "error"
        )
        return redirect("/recuperar")

    except (BadSignature, KeyError):
        flash(
            "El enlace de recuperación no es válido.",
            "error"
        )
        return redirect("/recuperar")


    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT correo, password_actualizada
        FROM usuarios
        WHERE correo = %s
        AND estado = 'Activo'
        """,
        (correo,)
    )

    usuario = cursor.fetchone()

    cursor.close()
    conexion.close()


    if not usuario:
        flash(
            "El enlace de recuperación no es válido.",
            "error"
        )
        return redirect("/recuperar")


    if str(usuario["password_actualizada"]) != fecha_token:
        flash(
            "Este enlace ya fue utilizado.",
            "error"
        )
        return redirect("/recuperar")


    if request.method == "POST":

        nueva_password = request.form["nueva_password"]
        confirmar_password = request.form["confirmar_password"]

        if nueva_password != confirmar_password:
            flash(
                "Las contraseñas no coinciden.",
                "error"
            )
            return redirect(
                f"/restablecer-password/{token}"
            )

        if len(nueva_password) < 6:
            flash(
                "La contraseña debe tener mínimo 6 caracteres.",
                "error"
            )
            return redirect(
                f"/restablecer-password/{token}"
            )


        password_segura = generate_password_hash(
            nueva_password
        )

        conexion = obtener_conexion()
        cursor = conexion.cursor()

        cursor.execute(
            """
            UPDATE usuarios
            SET password = %s,
                password_actualizada = NOW()
            WHERE correo = %s
            """,
            (
                password_segura,
                correo
            )
        )

        conexion.commit()

        cursor.close()
        conexion.close()

        flash(
            "Contraseña actualizada correctamente. "
            "Ya puedes iniciar sesión.",
            "success"
        )

        return redirect("/login")


    return render_template(
        "auth/restablecer_password.html",
        token=token
    )
    
@app.route("/contacto", methods=["POST"])
def contacto():

    nombre = request.form["nombre"].strip()
    correo = request.form["correo"].strip().lower()
    contenido = request.form["mensaje"].strip()

    if not nombre or not correo or not contenido:

        flash(
            "Completa todos los campos del formulario.",
            "error"
        )

        return redirect("/#contacto")

    try:

        enviar_correo_contacto(
            nombre,
            correo,
            contenido
        )

        flash(
            "Mensaje enviado correctamente.",
            "success"
        )

    except Exception as error:

        print("Error enviando mensaje:", error)

        flash(
            "No fue posible enviar el mensaje.",
            "error"
        )

    return redirect("/#contacto")
#============================================
# EJECUTAR APLICACIÓN
# Debe permanecer siempre al final
# ==================================================

if __name__ == "__main__":
    app.run(debug=True)
    