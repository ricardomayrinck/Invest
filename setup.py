#!/usr/bin/env python3
"""Setup script for Invest - Investment Portfolio Manager"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="Invest",
    version="1.0.0",
    author="Investment Manager",
    description="A comprehensive investment portfolio management GUI application",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/Invest",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Intended Audience :: End Users/Desktop",
        "Topic :: Office/Business :: Financial",
        "Natural Language :: Portuguese (Brazilian)",
    ],
    python_requires=">=3.10",
    install_requires=[
        "pandas>=2.0.0",
        "yfinance>=0.2.32",
        "brfinance>=0.1.0",
        "requests>=2.31.0",
        "beautifulsoup4>=4.12.0",
    ],
    entry_points={
        "console_scripts": [
            "invest=Investimentos.Investimentos_GUI:main",
        ],
    },
)
