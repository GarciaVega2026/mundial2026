import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

# Configuración básica
app.secret_key = 'clave_secreta_para_sesiones' # Necesario para el login
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mundial2026.db' # Crea el archivo de base de datos
db = SQLAlchemy(app)



# ==========================================
# 📊 MODELOS DE LA BASE DE DATOS
# ==========================================

# Tabla de Usuarios
class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    contrasena = db.Column(db.String(50), nullable=False)

# Tabla de Partidos
class Partido(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    equipo_local = db.Column(db.String(50), nullable=False)
    equipo_visitante = db.Column(db.String(50), nullable=False)
    bandera_local = db.Column(db.String(10)) # Código ISO del país (ej: 'mx')
    bandera_visitante = db.Column(db.String(10))

# Tabla de Apuestas
class Apuesta(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'))
    partido_id = db.Column(db.Integer, db.ForeignKey('partido.id'))
    goles_local = db.Column(db.Integer)
    goles_visitante = db.Column(db.Integer)

# ==========================================
# 🌍 RUTAS DE LA PÁGINA WEB
# ==========================================

# ... (Mantén tus importaciones y configuraciones igual)

# --- NUEVA RUTA: Panel de Administración ---
@app.route('/admin')
def admin_panel():
    # Seguridad: Si no es Gabryel o no está logueado, rebota al index
    if session.get('nombre') != 'GabryelGarcia':
        flash('No tienes permisos para acceder aquí.')
        return redirect(url_for('index'))
    
    partidos = Partido.query.all()
    return render_template('admin.html', partidos=partidos)

# --- NUEVA RUTA: Agregar Partido ---
@app.route('/admin/agregar', methods=['POST'])
def agregar_partido():
    if session.get('nombre') == 'GabryelGarcia':
        nuevo = Partido(
            equipo_local=request.form['local'],
            equipo_visitante=request.form['visitante'],
            bandera_local=request.form['b_local'].lower(),
            bandera_visitante=request.form['b_visitante'].lower()
        )
        db.session.add(nuevo)
        db.session.commit()
        flash('Partido añadido con éxito.')
    return redirect(url_for('admin_panel'))

# --- NUEVA RUTA: Eliminar Partido ---
@app.route('/admin/eliminar/<int:id>')
def eliminar_partido(id):
    if session.get('nombre') == 'GabryelGarcia':
        partido = Partido.query.get(id)
        # También borramos las apuestas de ese partido para no dejar basura
        Apuesta.query.filter_by(partido_id=id).delete()
        db.session.delete(partido)
        db.session.commit()
        flash('Partido eliminado.')
    return redirect(url_for('admin_panel'))

# ... (El resto de tus rutas de login y registro se quedan igual)


# Página Principal: Lista de partidos y apuestas
@app.route('/')
def index():
    # Si el usuario no ha iniciado sesión, lo mandamos al login
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
    
    partidos = Partido.query.all()
    # Buscamos las apuestas que el usuario ya ha hecho
    apuestas_usuario = Apuesta.query.filter_by(usuario_id=session['usuario_id']).all()
    
    # Creamos un diccionario para saber fácilmente qué partido ya fue apostado
    apuestas_dict = {a.partido_id: a for a in apuestas_usuario}
    
    return render_template('index.html', partidos=partidos, apuestas=apuestas_dict)

# Ruta para Registrarse
@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        nombre = request.form['nombre']
        contrasena = request.form['contrasena']
        
        # Guardar en la base de datos
        nuevo_usuario = Usuario(nombre=nombre, contrasena=contrasena)
        db.session.add(nuevo_usuario)
        db.session.commit()
        
        flash('¡Te has registrado con éxito! Ahora inicia sesión.')
        return redirect(url_for('login'))
        
    return render_template('registro.html')

# Ruta para Iniciar Sesión
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        nombre = request.form['nombre']
        contrasena = request.form['contrasena']
        
        usuario = Usuario.query.filter_by(nombre=nombre, contrasena=contrasena).first()
        
        if usuario:
            session['usuario_id'] = usuario.id # Guardamos al usuario en la sesión
            session['nombre'] = usuario.nombre
            return redirect(url_for('index'))
        else:
            flash('Usuario o contraseña incorrectos.')
            
    return render_template('login.html')

# Ruta para cerrar sesión
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# Ruta para guardar la apuesta
@app.route('/apostar/<int:partido_id>', methods=['POST'])
def apostar(partido_id):
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
        
    goles_l = request.form['goles_local']
    goles_v = request.form['goles_visitante']
    
    # Verificamos si ya existía una apuesta para actualizarla
    apuesta_existente = Apuesta.query.filter_by(
        usuario_id=session['usuario_id'], 
        partido_id=partido_id
    ).first()
    
    if apuesta_existente:
        apuesta_existente.goles_local = goles_l
        apuesta_existente.goles_visitante = goles_v
    else:
        nueva_apuesta = Apuesta(
            usuario_id=session['usuario_id'],
            partido_id=partido_id,
            goles_local=goles_l,
            goles_visitante=goles_v
        )
        db.session.add(nueva_apuesta)
        
    db.session.commit()
    flash('¡Apuesta guardada con éxito!')
    return redirect(url_for('index'))

# ==========================================
# 🏁 INICIALIZACIÓN
# ==========================================
if __name__ == '__main__':
    # Este bloque crea la base de datos y agrega partidos de prueba si está vacía
    with app.app_context():
        db.create_all()
        if not Partido.query.first():
            # Añadimos unos partidos de inauguración (puedes añadir más)
            p1 = Partido(equipo_local="Mexico", equipo_visitante="Sudáfrica", bandera_local="mx", bandera_visitante="za")
            p2 = Partido(equipo_local="Estados Unidos", equipo_visitante="Paraguay", bandera_local="us", bandera_visitante="py")
            p3 = Partido(equipo_local="Canadá", equipo_visitante="Bosnia", bandera_local="ca", bandera_visitante="ba")
            db.session.add_all([p1, p2, p3])
            db.session.commit()
            
    app.run(debug=True)

