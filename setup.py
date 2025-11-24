#!/usr/bin/env python3
"""
Setup script for Crazyflie MCP Server
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

# Read requirements
requirements_file = Path(__file__).parent / "requirements.txt"
requirements = []
if requirements_file.exists():
    requirements = [
        line.strip()
        for line in requirements_file.read_text(encoding="utf-8").split("\n")
        if line.strip() and not line.startswith("#")
    ]

setup(
    name="crazyflie-mcp",
    version="0.1.0",
    description="MCP Server for controlling Crazyflie drones with Motion Capture and AI Deck support",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Crazyflie Developer",
    author_email="dev@example.com",
    url="https://github.com/yourusername/crazyflight_mcp",
    license="MIT",

    packages=find_packages(),
    include_package_data=True,

    python_requires=">=3.8",
    install_requires=requirements,

    entry_points={
        "console_scripts": [
            "crazyflie-mcp=mcp_server:main",
        ],
    },

    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Robotics",
        "Topic :: Scientific/Engineering",
    ],

    keywords="crazyflie drone mcp control mocap ai-deck",

    project_urls={
        "Documentation": "https://github.com/yourusername/crazyflight_mcp",
        "Source": "https://github.com/yourusername/crazyflight_mcp",
        "Tracker": "https://github.com/yourusername/crazyflight_mcp/issues",
    },
)
