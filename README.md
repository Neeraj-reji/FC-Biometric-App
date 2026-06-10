### Biometric connector App

A generic, configuration-driven Frappe application designed to seamlessly bridge physical biometric attendance hardware with the ERPNext HRMS module without requiring custom development.

### App Architecture
erpnext_biometric_connector/
├── utils/
│   ├── base_processor.py   # Abstract base class enforcing standard device mapping
│   ├── essl_processor.py   # eSSL SOAP XML API network implementation
│   └── zkteco_processor.py # ZKTeco integration blueprint framework
└── doctype/
    └── biometric_settings/ # UI Dashboard and unified validation/processing engine
### Installation

You can install this app using the [bench](https://github.com/frappe/bench) CLI:

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch develop
bench  --site {site name} install-app biometric_connector_app
```
### Configure the UI
Search for Biometric Settings in your Frappe Awesomebar.

Check Enable and select your biometric device Brand (e.g., eSSL).

Input your API Endpoint URL (e.g., http://<IP>:<PORT>/faircode/WebAPIService.asmx).

Enter your API Username and secure Password.

Add your physical machine serial numbers into the Devices child table grid.

Click Save. The app will run an immediate 3-second network ping test to ensure the configuration is valid.
### Match Employee IDs
To let logs map correctly, ensure the Attendance Device ID field on your standard Employee profiles matches the exact numeric ID assigned to that user on the physical biometric machine.
### Contributing

This app uses `pre-commit` for code formatting and linting. Please [install pre-commit](https://pre-commit.com/#installation) and enable it for this repository:

```bash
cd apps/biometric_connector_app
pre-commit install
```

Pre-commit is configured to use the following tools for checking and formatting your code:

- ruff
- eslint
- prettier
- pyupgrade

### CI

This app can use GitHub Actions for CI. The following workflows are configured:

- CI: Installs this app and runs unit tests on every push to `develop` branch.
- Linters: Runs [Frappe Semgrep Rules](https://github.com/frappe/semgrep-rules) and [pip-audit](https://pypi.org/project/pip-audit/) on every pull request.


### License

mit
