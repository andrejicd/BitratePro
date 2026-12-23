AC_INIT([bitratepro], [1.0.0])
AM_INIT_AUTOMAKE([foreign subdir-objects])

TUXBOX_APPS_DIRECTORY

PKG_PROG_PKG_CONFIG

AC_PROG_CC
AC_PROG_CXX
LT_INIT

AM_PATH_PYTHON
AC_PYTHON_DEVEL

PKG_CHECK_MODULES([ENIGMA2], [enigma2])

AC_CONFIG_FILES([
Makefile
bitratepro/Makefile
bitratepro/bitratecalc/Makefile
])

AC_OUTPUT
