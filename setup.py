from setuptools import find_namespace_packages, setup

PACKAGE = "gi_automaton"

setup(
    package_dir={"": "."},
    packages=find_namespace_packages(include=[PACKAGE, f"{PACKAGE}.*"], exclude=["*__pycache__*"]),
)
