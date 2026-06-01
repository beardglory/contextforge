from setuptools import setup, find_packages

setup(
    name="contextforge",
    version="1.0.0",
    description="Transform any codebase into optimized LLM context",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="ContextForge",
    py_modules=["contextforge"],
    entry_points={
        "console_scripts": [
            "contextforge=contextforge:main",
        ],
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: Free for Open Source",
        "Programming Language :: Python :: 3",
        "Topic :: Software Development :: Code Generators",
        "Topic :: Utilities",
    ],
)
