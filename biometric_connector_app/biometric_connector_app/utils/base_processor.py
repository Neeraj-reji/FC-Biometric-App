import frappe

class BaseBiometricProcessor:
    def __init__(self, settings):
        self.settings = settings
        self.api_endpoint = settings.api_endpoint
        self.username = settings.username
        self.password = settings.password

    def fetch_logs(self, device_id, from_time, to_time):
        """Must return a list of dicts: [{'employee_id': 'X', 'timestamp': datetime_obj}]"""
        raise NotImplementedError("Each biometric brand processor must implement fetch_logs method.")