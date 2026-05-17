import heapq
from collections import deque

from event import Event
from entities import Employee, Client, QueueTracker
from distributions import positive_normal, exponential
from events import (
    ARRIVAL,
    SELLER_FINISH,
    TECHNICIAN_FINISH,
    SPECIALIST_FINISH,
)

PRICES = {1: 0, 2: 350, 3: 500, 4: 750}


class Simulation:

    def __init__(self, rng, verbose=True):

        self.rng = rng
        self.verbose = verbose
        self.clock = 0
        self.event_list = []

        # ======================================================
        # CLIENTES / DINERO
        # ======================================================

        self.client_counter = 0
        self.total_profit = 0
        self.service_type_counts = {1: 0, 2: 0, 3: 0, 4: 0}

        # ======================================================
        # ESTADISTICAS
        # ======================================================

        self.clients_completed = 0
        self.total_time_in_system = 0
        self.total_waiting_time = 0

        # ======================================================
        # EMPLEADOS
        # ======================================================

        self.sellers = [Employee(i) for i in range(2)]
        self.technicians = [Employee(i) for i in range(3)]
        self.specialists = [Employee(0)]

        # ======================================================
        # COLAS
        # ======================================================

        self.seller_queue = deque()
        self.technician_queue = deque()
        self.specialist_queue = deque()

        # ======================================================
        # TRACKERS DE COLA
        # ======================================================

        self.seller_tracker = QueueTracker()
        self.tech_tracker = QueueTracker()
        self.spec_tracker = QueueTracker()

    # ==========================================================
    # LOG
    # ==========================================================

    def _log(self, msg):
        if self.verbose:
            print(msg)

    # ==========================================================
    # EVENT LIST
    # ==========================================================

    def schedule_event(self, event):
        heapq.heappush(self.event_list, event)

    def next_event(self):
        return heapq.heappop(self.event_list)

    # ==========================================================
    # MAIN LOOP
    # ==========================================================

    def run(self, until):
        while self.event_list:
            event = self.next_event()
            if event.time > until:
                break
            self.clock = event.time
            self._log(f"[{self.clock:.2f}] {event.event_type}")
            self.process_event(event)

    # ==========================================================
    # EVENT PROCESSOR
    # ==========================================================

    def process_event(self, event):
        if event.event_type == ARRIVAL:
            self.handle_arrival(event)
        elif event.event_type == SELLER_FINISH:
            self.handle_finish_seller(event)
        elif event.event_type == TECHNICIAN_FINISH:
            self.handle_finish_technician(event)
        elif event.event_type == SPECIALIST_FINISH:
            self.handle_finish_specialist(event)

    # ==========================================================
    # EMPLOYEE MANAGEMENT
    # ==========================================================

    def get_free_employee(self, employees):
        for employee in employees:
            if not employee.busy:
                return employee
        return None

    # ==========================================================
    # SERVICE TYPE
    # ==========================================================

    def generate_service_type(self):
        u = self.rng.random()
        if u < 0.45:
            return 1
        elif u < 0.70:
            return 2
        elif u < 0.80:
            return 3
        else:
            return 4

    # ==========================================================
    # NEXT ARRIVAL
    # ==========================================================

    def schedule_next_arrival(self):
        interarrival = exponential(self.rng, 1 / 20)
        arrival_time = self.clock + interarrival
        service_type = self.generate_service_type()
        client = Client(self.client_counter, arrival_time, service_type)
        self.client_counter += 1
        self.schedule_event(Event(arrival_time, ARRIVAL, client))

    # ==========================================================
    # ARRIVAL
    # ==========================================================

    def handle_arrival(self, event):
        client = event.data
        self._log(
            f"[{self.clock:.2f}] "
            f"Cliente {client.client_id} llega "
            f"(tipo {client.service_type})"
        )
        self.schedule_next_arrival()

        seller = self.get_free_employee(self.sellers)
        if seller:
            self.start_seller_service(client, seller)
        else:
            client.queue_entry_time = self.clock
            self.seller_queue.append(client)
            self.seller_tracker.join(self.clock)
            self._log(
                f"[{self.clock:.2f}] "
                f"Cliente {client.client_id} "
                f"entra cola vendedor"
            )

    # ==========================================================
    # SELLER SERVICE
    # ==========================================================

    def start_seller_service(self, client, seller):
        seller.busy = True
        seller.current_client = client
        seller.service_start_time = self.clock

        client.total_waiting_time += self.clock - client.queue_entry_time

        service_time = positive_normal(self.rng, 5, 2)
        finish_time = self.clock + service_time

        self.schedule_event(Event(
            finish_time,
            SELLER_FINISH,
            {"client": client, "seller": seller},
        ))

        self._log(
            f"[{self.clock:.2f}] "
            f"Cliente {client.client_id} "
            f"comienza vendedor {seller.employee_id}"
        )

    def handle_finish_seller(self, event):
        client = event.data["client"]
        seller = event.data["seller"]

        seller.busy = False
        seller.current_client = None
        seller.total_busy_time += self.clock - seller.service_start_time

        self._log(
            f"[{self.clock:.2f}] "
            f"Cliente {client.client_id} "
            f"termina vendedor"
        )

        if self.seller_queue:
            next_client = self.seller_queue.popleft()
            self.seller_tracker.leave(self.clock)
            self.start_seller_service(next_client, seller)

        if client.service_type in [1, 2]:
            self.send_to_technician(client)
        elif client.service_type == 3:
            self.send_to_specialist(client)
        else:
            self.client_leaves_system(client)

    # ==========================================================
    # TECHNICIAN FLOW
    # ==========================================================

    def send_to_technician(self, client):
        technician = self.get_free_employee(self.technicians)
        if technician:
            self.start_technician_service(client, technician)
        else:
            specialist = self.get_free_employee(self.specialists)
            if specialist and not self.specialist_queue:
                self.start_specialist_service(client, specialist)
            else:
                client.queue_entry_time = self.clock
                self.technician_queue.append(client)
                self.tech_tracker.join(self.clock)
                self._log(
                    f"[{self.clock:.2f}] "
                    f"Cliente {client.client_id} "
                    f"entra cola técnico"
                )

    def start_technician_service(self, client, technician):
        technician.busy = True
        technician.current_client = client
        technician.service_start_time = self.clock

        client.total_waiting_time += self.clock - client.queue_entry_time

        service_time = exponential(self.rng, 1 / 20)
        finish_time = self.clock + service_time

        self.schedule_event(Event(
            finish_time,
            TECHNICIAN_FINISH,
            {"client": client, "technician": technician},
        ))

        self._log(
            f"[{self.clock:.2f}] "
            f"Cliente {client.client_id} "
            f"comienza técnico {technician.employee_id}"
        )

    def handle_finish_technician(self, event):
        client = event.data["client"]
        technician = event.data["technician"]

        technician.busy = False
        technician.current_client = None
        technician.total_busy_time += self.clock - technician.service_start_time

        self._log(
            f"[{self.clock:.2f}] "
            f"Cliente {client.client_id} "
            f"termina técnico"
        )

        self.client_leaves_system(client)

        if self.technician_queue:
            next_client = self.technician_queue.popleft()
            self.tech_tracker.leave(self.clock)
            self.start_technician_service(next_client, technician)

    # ==========================================================
    # SPECIALIST FLOW
    # ==========================================================

    def send_to_specialist(self, client):
        specialist = self.get_free_employee(self.specialists)
        if specialist:
            self.start_specialist_service(client, specialist)
        else:
            client.queue_entry_time = self.clock
            self.specialist_queue.append(client)
            self.spec_tracker.join(self.clock)
            self._log(
                f"[{self.clock:.2f}] "
                f"Cliente {client.client_id} "
                f"entra cola especialista"
            )

    def start_specialist_service(self, client, specialist):
        specialist.busy = True
        specialist.current_client = client
        specialist.service_start_time = self.clock

        client.total_waiting_time += self.clock - client.queue_entry_time

        service_time = exponential(self.rng, 1 / 15)
        finish_time = self.clock + service_time

        self.schedule_event(Event(
            finish_time,
            SPECIALIST_FINISH,
            {"client": client, "specialist": specialist},
        ))

        self._log(
            f"[{self.clock:.2f}] "
            f"Cliente {client.client_id} "
            f"comienza especialista"
        )

    def handle_finish_specialist(self, event):
        client = event.data["client"]
        specialist = event.data["specialist"]

        specialist.busy = False
        specialist.current_client = None
        specialist.total_busy_time += self.clock - specialist.service_start_time

        self._log(
            f"[{self.clock:.2f}] "
            f"Cliente {client.client_id} "
            f"termina especialista"
        )

        self.client_leaves_system(client)

        # Prioridad: cambio de equipo primero, luego reparaciones
        if self.specialist_queue:
            next_client = self.specialist_queue.popleft()
            self.spec_tracker.leave(self.clock)
            self.start_specialist_service(next_client, specialist)
        elif self.technician_queue:
            next_client = self.technician_queue.popleft()
            self.tech_tracker.leave(self.clock)
            self.start_specialist_service(next_client, specialist)

    # ==========================================================
    # CLIENT EXIT
    # ==========================================================

    def client_leaves_system(self, client):
        self.total_profit += PRICES[client.service_type]
        self.service_type_counts[client.service_type] += 1
        self.clients_completed += 1
        self.total_time_in_system += self.clock - client.arrival_time
        self.total_waiting_time += client.total_waiting_time
        self._log(
            f"[{self.clock:.2f}] "
            f"Cliente {client.client_id} sale"
        )

    # ==========================================================
    # UTILIZATION
    # ==========================================================

    def print_utilization(self, employees, title):
        print()
        print(title)
        for emp in employees:
            utilization = (emp.total_busy_time / self.clock) * 100
            print(f"  Empleado {emp.employee_id}: {utilization:.2f}%")

    # ==========================================================
    # UNATTENDED CLIENTS
    # ==========================================================

    def unattended_clients(self):
        being_served = [
            emp.current_client
            for emp in self.sellers + self.technicians + self.specialists
            if emp.busy and emp.current_client is not None
        ]
        return {
            "cola_vendedor": list(self.seller_queue),
            "cola_tecnico": list(self.technician_queue),
            "cola_especialista": list(self.specialist_queue),
            "en_servicio": being_served,
        }

    # ==========================================================
    # FINAL STATISTICS
    # ==========================================================

    def print_statistics(self):
        print()
        print("=" * 55)
        print("RESULTADOS")
        print("=" * 55)

        print(f"Ganancia total         : ${self.total_profit:.2f}")
        print(f"Clientes completados   : {self.clients_completed}")

        if self.clients_completed > 0:
            avg_system = self.total_time_in_system / self.clients_completed
            avg_wait = self.total_waiting_time / self.clients_completed
            print(f"Tiempo prom. en sistema: {avg_system:.2f} min")
            print(f"Tiempo prom. de espera : {avg_wait:.2f} min")

        # ======================================================
        # DESGLOSE POR TIPO DE SERVICIO
        # ======================================================

        print()
        print("DESGLOSE POR TIPO DE SERVICIO")
        labels = {
            1: "Garantía      (gratis)",
            2: "Sin garantía  ($350)  ",
            3: "Cambio equipo ($500)  ",
            4: "Venta equipo  ($750)  ",
        }
        for tipo, label in labels.items():
            cnt = self.service_type_counts[tipo]
            ingreso = cnt * PRICES[tipo]
            print(f"  Tipo {tipo} — {label}: {cnt:3d} clientes  →  ${ingreso:7.2f}")

        # ======================================================
        # CLIENTES NO ATENDIDOS
        # ======================================================

        no_atendidos = self.unattended_clients()
        total_pendientes = sum(len(v) for v in no_atendidos.values())
        print()
        print(f"Clientes pendientes al cierre: {total_pendientes}")
        if no_atendidos["cola_vendedor"]:
            ids = [c.client_id for c in no_atendidos["cola_vendedor"]]
            print(f"  En cola vendedor        : {ids}")
        if no_atendidos["cola_tecnico"]:
            ids = [c.client_id for c in no_atendidos["cola_tecnico"]]
            print(f"  En cola técnico         : {ids}")
        if no_atendidos["cola_especialista"]:
            ids = [c.client_id for c in no_atendidos["cola_especialista"]]
            print(f"  En cola especialista    : {ids}")
        if no_atendidos["en_servicio"]:
            ids = [c.client_id for c in no_atendidos["en_servicio"]]
            print(f"  En servicio (incompleto): {ids}")

        # ======================================================
        # ESTADISTICAS DE COLAS
        # ======================================================

        print()
        print("ESTADÍSTICAS DE COLAS")
        for nombre, tracker in [
            ("Vendedor    ", self.seller_tracker),
            ("Técnico     ", self.tech_tracker),
            ("Especialista", self.spec_tracker),
        ]:
            avg_len = tracker.average_length(self.clock)
            print(
                f"  Cola {nombre}: "
                f"máx {tracker.max_length}  "
                f"promedio {avg_len:.4f}"
            )

        # ======================================================
        # UTILIZACION
        # ======================================================

        self.print_utilization(self.sellers, "VENDEDORES")
        self.print_utilization(self.technicians, "TECNICOS")
        self.print_utilization(self.specialists, "ESPECIALISTAS")
