class QueueTracker:
    """Registra longitud máxima y promedio ponderado en el tiempo de una cola."""

    def __init__(self):
        self.current_length = 0
        self.max_length = 0
        self._area = 0.0
        self._last_change_time = 0.0

    def join(self, clock):
        self._area += (clock - self._last_change_time) * self.current_length
        self._last_change_time = clock
        self.current_length += 1
        if self.current_length > self.max_length:
            self.max_length = self.current_length

    def leave(self, clock):
        self._area += (clock - self._last_change_time) * self.current_length
        self._last_change_time = clock
        self.current_length -= 1

    def average_length(self, total_time):
        if total_time <= 0:
            return 0.0
        remaining = (total_time - self._last_change_time) * self.current_length
        return (self._area + remaining) / total_time


class Client:

    def __init__(
        self,
        client_id,
        arrival_time,
        service_type
    ):

        self.client_id = client_id

        self.arrival_time = arrival_time

        self.service_type = service_type

        self.queue_entry_time = arrival_time

        self.total_waiting_time = 0


class Employee:

    def __init__(self, employee_id):

        self.employee_id = employee_id

        self.busy = False

        self.current_client = None

        self.service_start_time = 0

        self.total_busy_time = 0