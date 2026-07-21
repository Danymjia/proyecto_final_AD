import itertools
from locust import HttpUser, task, between

# Generador global de IDs de estudiante para asignar un usuario distinto a cada User de Locust
user_counter = itertools.count(1)

class EstudianteLocustUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        """Asigna credenciales únicas de estudiante a cada usuario virtual e inicia sesión."""
        user_num = next(user_counter)
        # Ciclo sobre los 100 estudiantes precargados (EST001 a EST100)
        index = ((user_num - 1) % 100) + 1
        self.student_code = f"EST{index:03d}"
        self.password = "password123"
        self.authenticated = False

        # Realizar Login
        response = self.client.post("/login", data={
            "login_identifier": self.student_code,
            "password": self.password
        }, name="/login")

        if response.status_code == 200 and ("Bienvenido" in response.text or "Tareas" in response.text):
            self.authenticated = True

    @task(3)
    def listar_tareas(self):
        """Simula la navegación a la lista de tareas."""
        self.client.get("/tareas", name="/tareas [Listar]")

    @task(2)
    def ver_detalle_tarea(self):
        """Simula la visualización de los detalles de la tarea TAR-101 (ID 1)."""
        self.client.get("/tareas/1", name="/tareas/1 [Detalle]")

    @task(1)
    def entregar_tarea(self):
        """Simula el envío de una entrega para la tarea activa TAR-101 (ID 1)."""
        if not self.authenticated:
            return

        payload = {
            "respuesta_texto": f"Solución enviada por {self.student_code} durante prueba de carga Locust."
        }
        self.client.post("/tareas/1/entregar", data=payload, name="/tareas/1/entregar [Envío]")

    @task(2)
    def consultar_mis_entregas(self):
        """Simula la consulta del historial de entregas."""
        self.client.get("/mis-entregas", name="/mis-entregas [Historial]")
