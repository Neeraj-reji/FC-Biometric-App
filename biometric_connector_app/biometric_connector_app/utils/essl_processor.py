
import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from biometric_connector_app.biometric_connector_app.utils.base_processor import BaseBiometricProcessor
import frappe

class ESSLProcessor(BaseBiometricProcessor):
    def __init__(self, settings):
        self.settings = settings
        self.api_endpoint = settings.api_endpoint
        self.username = settings.username
        # Safely fetch the decrypted password string from Frappe's secure storage
        self.password = settings.get_password("password")

    def fetch_logs(self, device_id, from_time, to_time):
        headers = {
            'Content-Type': 'text/xml; charset=utf-8',
            'SOAPAction': 'http://tempuri.org/GetTransactionsLog'
        }

        clean_username = str(self.username).strip() if self.username else ""
        clean_password = str(self.password).strip() if self.password else ""
        clean_device_id = str(device_id).strip()

        from_time_str = from_time.strftime("%Y-%m-%d %H:%M:%S")
        to_time_str = to_time.strftime("%Y-%m-%d %H:%M:%S")

        payload = f"""<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">  
  <soap:Body>
    <GetTransactionsLog xmlns="http://tempuri.org/">
      <FromDateTime>{from_time_str}</FromDateTime>
      <ToDateTime>{to_time_str}</ToDateTime>
      <SerialNumber>{clean_device_id}</SerialNumber>
      <UserName>{clean_username}</UserName>
      <UserPassword>{clean_password}</UserPassword>
      <strDataList></strDataList>
    </GetTransactionsLog>
  </soap:Body>
</soap:Envelope>"""

        raw_logs = []
        try:
            response = requests.post(self.api_endpoint, data=payload, headers=headers, timeout=60)
            
            if response.status_code == 200:
                raw_logs = self.parse_xml(response.text, clean_device_id)
            else:
                frappe.log_error(
                    f"eSSL API call failed for device {clean_device_id} with status {response.status_code}",
                    "Biometric Connector Error"
                )
        except Exception:
            frappe.log_error(frappe.get_traceback(), f"eSSL Network Connection Error for {clean_device_id}")
        
        return raw_logs

    def parse_xml(self, xml_content, device_id):
        namespace = {'soap': 'http://schemas.xmlsoap.org/soap/envelope/', 'ns': 'http://tempuri.org/'}
        try:
            root = ET.fromstring(xml_content)
        except Exception:
            return []
            
        str_data_list_elem = root.find('.//ns:strDataList', namespace)
        
        result_status_elem = root.find('.//ns:GetTransactionsLogResult', namespace)
        if result_status_elem is not None and result_status_elem.text == "Unathorised User":
            frappe.log_error(f"eSSL Authentication rejected for device {device_id}", "Biometric Connector Error")
            return []

        if str_data_list_elem is None or not str_data_list_elem.text or not str_data_list_elem.text.strip():
            return []

        lines = str_data_list_elem.text.strip().split('\n')
        parsed_data = []

        for line in lines:
            parts = line.strip().split('\t')
            if len(parts) >= 2:
                employee_id = parts[0].strip()
                timestamp_str = parts[1].strip()
                try:
                    timestamp = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
                    parsed_data.append({
                        "employee_id": employee_id,
                        "timestamp": timestamp
                    })
                except ValueError:
                    continue
        return parsed_data