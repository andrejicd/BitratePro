from os.path import dirname, join
import re
from setuptools import setup
import setup_translate


def _read_version():
	init_path = join(dirname(__file__), "bitratepro", "__init__.py")
	with open(init_path, encoding="utf-8") as init_file:
		match = re.search(r'^__version__\s*=\s*"([^"]+)"', init_file.read(), re.MULTILINE)
	return match.group(1) if match else "2.0"


pkg = "Extensions.BitratePro"
setup(
	name="enigma2-plugin-extensions-bitratepro",
	version=_read_version(),
	description="BitratePro",
	package_dir={pkg: "bitratepro"},
	packages=[pkg],
	package_data={pkg: ["images/*.png", "*.png", "*.xml", "locale/*/LC_MESSAGES/*.mo"]},
	cmdclass=setup_translate.cmdclass,
)
