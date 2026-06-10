# Copyright (c) 2026, Neeraj R and contributors
# For license information, please see license.txt

# import frappe
# from frappe.model.document import Document


# class BiometricSettings(Document):
# 	pass


import frappe
from frappe.model.document import Document
from frappe import _
import requests
from urllib.parse import urlparse
from datetime import datetime, timedelta
from collections import defaultdict
from biometric_connector_app.biometric_connector_app.utils.essl_processor import ESSLProcessor

class BiometricSettings(Document):
    def validate(self):
        """
        Frappe framework lifecycle hook that executes automatically before the document is saved.
        """
        if self.enable:
            self.validate_api_endpoint()

    def validate_api_endpoint(self):
        if not self.api_endpoint:
            frappe.throw(_("API Endpoint is required when Biometric Sync is enabled."))

        # 1. Structural Format Validation
        parsed_url = urlparse(self.api_endpoint)
        if not parsed_url.scheme or not parsed_url.netloc:
            frappe.throw(
                _("Invalid API Endpoint format. Ensure it follows a valid structure (e.g., 'http://192.168.1.100/aquatech/WebAPIService.asmx').")
            )

        # 2. Network Reachability Check
        try:
            # Send a fast HEAD request with a tight timeout to see if the target server responds
            print(f" Testing network reachability for: {self.api_endpoint}")
            response = requests.head(self.api_endpoint, timeout=4.0)
            
            # Note: eSSL servers often return a 405 Method Not Allowed or 404 for HEAD requests 
            # if they expect strict POST payloads, but any response status code code (even an error code) 
            # proves the IP address is alive and reachable on the network!
            
        except requests.exceptions.Timeout:
            frappe.throw(
                _("Connection Timed Out! The biometric API server at {0} took too long to respond. Please check your network route.").format(self.api_endpoint)
            )
        except requests.exceptions.ConnectionError:
            frappe.throw(
                _("Network Unreachable! Could not establish a connection to {0}. Verify the IP address, port routing, or local network firewall.").format(self.api_endpoint)
            )
        except Exception as e:
            frappe.msgprint(_("Network warning during verification: {0}").format(str(e)))

@frappe.whitelist()
def sync_biometric_attendance():
    """
    Main background or manual action runner triggered by user or scheduler hook.
    """
    settings = frappe.get_single("Biometric Settings")
    
    if not settings.enable:
        frappe.log_error("Biometric Sync skipped: Enable is unchecked", "Biometric Settings")
        return

    # Dynamic factory selection based on the UI dropdown
    if settings.brand == "eSSL":
        processor = ESSLProcessor(settings)
    elif settings.brand == "ZKTeco":
        # Placeholder for future expansion:
        from biometric_connector_app.biometric_connector_app.utils.zkteco_processor import ZKTecoProcessor
        processor = ZKTecoProcessor(settings)
    else:
        frappe.log_error("Unsupported Biometric Brand Selection", "Biometric Settings Error")
        return

    now = datetime.now()
    from_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
    # from_time = (now-timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)   

    for device in settings.devices:
        # Fetch data normalized across device protocols
        logs = processor.fetch_logs( device.device_serial_no, from_time, now)
        if not logs:
            continue

        # Group timestamps by Employee ID
        employee_logs = defaultdict(list)
        for log in logs:
            employee_logs[log['employee_id']].append(log['timestamp'])

        process_and_save_checkins(employee_logs,  device.device_serial_no)

def process_and_save_checkins(employee_logs, device_id):
    """
    Processes logs globally for all employees using standard alternating IN/OUT logic.
    """
    print(" process_and_save_checkins function is running...")
    
    for employee_id, timestamps in employee_logs.items():
        # Ensure chronological order
        timestamps.sort()
        
        employee = frappe.db.get_value("Employee", {"attendance_device_id": employee_id})
        if not employee:
            frappe.log_error(f"Employee with Device ID {employee_id} not found in ERPNext", "Biometric Sync Warning")
            continue

        # Fetch the very last log type recorded in the system to decide the starting point
        last_log_type = frappe.db.get_value(
            "Employee Checkin",
            {"employee": employee},
            "log_type",
            order_by="time desc"
        )
        
        # Determine initial log type state
        current_log_type = "OUT" if last_log_type == "IN" else "IN"

        for ts in timestamps:
            # Capture the current log type for this specific timestamp
            assigned_type = current_log_type
            
            # ALWAYS alternate the switch for the NEXT timestamp, regardless of duplication
            current_log_type = "OUT" if current_log_type == "IN" else "IN"

            # Now safely skip database insertion if this specific timestamp is already saved
            if frappe.db.exists("Employee Checkin", {"employee": employee, "time": ts}):
                print(f"   ⏩ Log at {ts} already exists. Skipping insertion but preserving pattern alternation.")
                continue

            # Create the check-in with the correctly sequenced log type
            create_checkin_doc(employee, ts, device_id, assigned_type)

def create_checkin_doc(employee, timestamp, device_id, log_type):
    try:
        checkin = frappe.get_doc({
            "doctype": "Employee Checkin",
            "employee": employee,
            "time": timestamp,
            "device_id": device_id,
            "log_type": log_type
        })
        checkin.insert(ignore_permissions=True)
        frappe.db.commit()
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Failed to save Employee Checkin record")
