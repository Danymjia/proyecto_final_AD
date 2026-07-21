from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user
from models import Tarea, Entrega

tareas_bp = Blueprint('tareas', __name__)

@tareas_bp.route('/')
@tareas_bp.route('/tareas')
@login_required
def listar_tareas():
    # Consulta directa a la Base de Datos en cada request (sin caché)
    tareas = Tarea.query.order_by(Tarea.fecha_limite.asc()).all()

    # Obtener IDs de tareas que el estudiante actual ya entregó
    entregas_usuario = Entrega.query.filter_by(estudiante_id=current_user.id).all()
    tareas_entregadas_ids = {e.tarea_id for e in entregas_usuario}

    return render_template(
        'tareas.html',
        tareas=tareas,
        tareas_entregadas_ids=tareas_entregadas_ids
    )

@tareas_bp.route('/tareas/<int:tarea_id>')
@login_required
def ver_tarea(tarea_id):
    tarea = Tarea.query.get_or_404(tarea_id)
    entrega_previa = Entrega.query.filter_by(
        tarea_id=tarea.id,
        estudiante_id=current_user.id
    ).first()

    return render_template(
        'tarea_detalle.html',
        tarea=tarea,
        entrega_previa=entrega_previa
    )
