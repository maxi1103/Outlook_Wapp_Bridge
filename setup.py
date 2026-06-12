from setuptools import setup, find_packages

setup(
    name="outlook-whatsapp-bridge",
    version="1.0.0",
    description="Bidirectional bridge between Microsoft Outlook and WhatsApp",
    author="Your Name",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.10",
    install_requires=[
        "pywin32>=306",
        "playwright>=1.40.0",
        "sqlalchemy>=2.0.0",
        "pydantic>=2.5.0",
        "pyyaml>=6.0",
        "loguru>=0.7.2",
        "requests>=2.31.0",
        "schedule>=1.2.0",
        "python-dateutil>=2.8.0",
    ],
    entry_points={
        "console_scripts": [
            "bridge=src.main:main",
        ],
    },
)
