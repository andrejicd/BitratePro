import gettext
from os.path import join

__version__ = "1.1.0"
__author__ = "andrejicd"
PLUGIN_LANGUAGE_DOMAIN = "BitratePro"

try:
	from Components.Language import language
	from Tools.Directories import SCOPE_PLUGINS, resolveFilename
except ImportError:
	def _(txt):
		return txt
else:
	def localeInit():
		gettext.bindtextdomain(
			PLUGIN_LANGUAGE_DOMAIN,
			resolveFilename(SCOPE_PLUGINS, join("Extensions", "BitratePro", "locale"))
		)

	def _(txt):
		translated = gettext.dgettext(PLUGIN_LANGUAGE_DOMAIN, txt)
		if translated == txt:
			translated = gettext.gettext(txt)
		return translated

	localeInit()
	language.addCallback(localeInit)
