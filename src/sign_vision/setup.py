import os
import glob
from setuptools import find_packages, setup

package_name = "sign_vision"

setup(
    name=package_name,
    version="0.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        (
            os.path.join("share", package_name, "model"),
            glob.glob(os.path.join("model", "*.pt")) + glob.glob(os.path.join("model", "*.engine")),
        ),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="user",
    maintainer_email="user@todo.todo",
    description="TODO: Package description",
    license="MIT",
    extras_require={
        "test": [
            "pytest",
        ],
    },
    entry_points={
        "console_scripts": [
            "sign_translator = sign_vision.sign_translator_node:main",
            "sign_viewer = sign_vision.sign_viewer_node:main",
        ],
    },
)
