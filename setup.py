from setuptools import setup, find_packages

setup(
    name="inventrace",
    version="0.1.0",
    description="Multi-echelon inventory optimization for retail supply chains",
    packages=find_packages(exclude=["tests", "examples"]),
    install_requires=[
        "pandas",
        "numpy<2.4",
        "scipy",
        "stockpyl",
    ],
    extras_require={
        "dev": ["pytest"],
    },
    python_requires=">=3.9",
)
