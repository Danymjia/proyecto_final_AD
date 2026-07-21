from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from sqlalchemy.exc import IntegrityError
from extensions import db
from models import Tarea, Entrega

entregas_bp = Blueprint('entregas', __name__)

@entregas_bp.route('/tareas/<int:tarea_id>/entregar', methods=['POST'])
@login_required
def entregar_tarea(tarea_id):
    tarea = Tarea.query.get_or_404(tarea_id)
    respuesta_texto = request.form.get('respuesta_texto', '').strip()

    if not respuesta_texto:
        flash('La respuesta de la tarea no puede estar vacía.', 'danger')
        return redirect(url_for('tareas.ver_tarea', tarea_id=tarea.id))

    # 1. Validación de fecha límite en la aplicación
    if datetime.now() > tarea.fecha_limite:
        flash('❌ El plazo para enviar esta tarea ya ha vencido. No se aceptan entregas tardías.', 'danger')
        return redirect(url_for('tareas.ver_tarea', tarea_id=tarea.id))

    # 2. Validación de entrega previa en la aplicación
    entrega_existente = Entrega.query.filter_by(
        tarea_id=tarea.id,
        estudiante_id=current_user.id
    ).first()

    if entrega_existente:
        flash('⚠️ Ya has enviado una respuesta para esta tarea anteriormente.', 'warning')
        return redirect(url_for('tareas.ver_tarea', tarea_id=tarea.id))

    # 3. Inserción en la base de datos + captura de restricción UNIQUE a nivel de BD
    try:
        nueva_entrega = Entrega(
            tarea_id=tarea.id,
            estudiante_id=current_user.id,
            respuesta_texto=respuesta_texto,
            fecha_entrega=datetime.now()
        )
        db.session.add(nueva_entrega)
        db.session.commit()
        flash('✅ ¡Tarea entregada exitosamente!', 'success')
    except IntegrityError:
        db.session.rollback()
        flash('❌ Error: Ya existe un registro de entrega para esta tarea en el sistema (Restricción UNIQUE).', 'danger')
    except Exception as e:
        db.session.rollback()
        flash(f'❌ Error inesperado al procesar la entrega: {str(e)}', 'danger')

    return redirect(url_for('entregas.mis_entregas'))


@entregas_bp.route('/mis-entregas')
@login_required
def mis_entregas():
    # Consulta de las entregas del estudiante autenticado
    entregas = Entrega.query.filter_by(
        estudiante_id=current_user.id
    ).order_by(Entrega.fecha_entrega.desc()).all()

    return render_template('mis_entregas.html', entregas=entregas)
