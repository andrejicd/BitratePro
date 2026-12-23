from glob import glob
from os import listdir, makedirs
from os.path import basename, exists, join, splitext
import subprocess
from setuptools import Command
from setuptools.command.build import build as _build


class build_trans(Command):
	description = "Compile .po files into .mo files"

	def initialize_options(self):
		pass

	def finalize_options(self):
		pass

	def run(self):
		locale_dir = join("bitratepro", "locale")
		if not exists(locale_dir):
			print("locale directory not found -> no translation was compiled")
			return
		lang_domains = glob(join(locale_dir, "*.pot"))
		if lang_domains:
			for entry in listdir(locale_dir):
				if entry.endswith(".po"):
					src = join(locale_dir, entry)
					lang = splitext(entry)[0]
					destdir = join(locale_dir, lang, "LC_MESSAGES")
					if not exists(destdir):
						makedirs(destdir)
					for lang_domain in lang_domains:
						domain_name = splitext(basename(lang_domain))[0]
						dest = join(destdir, f"{domain_name}.mo")
						print(f"Language compile {src} -> {dest}")
						result = subprocess.run(["msgfmt", src, "-o", dest], check=False)
						if result.returncode != 0:
							raise RuntimeError(f"msgfmt failed for {src}")
		else:
			print("we got no domain -> no translation was compiled")


class build(_build):
	sub_commands = _build.sub_commands + [("build_trans", None)]

	def run(self):
		_build.run(self)


cmdclass = {
	"build": build,
	"build_trans": build_trans,
}
