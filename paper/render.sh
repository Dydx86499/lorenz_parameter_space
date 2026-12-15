set -eu
export FONTCONFIG_FILE=$PWD/fonts.conf
export HOME=$PWD/cache XDG_RUNTIME_DIR=$PWD/cache SAL_USE_VCLPLUGIN=svp
export URE_BOOTSTRAP=vnd.sun.star.pathname:/usr/lib/libreoffice/program/fundamentalrc
export LD_LIBRARY_PATH=/usr/lib/libreoffice/program
/usr/bin/python3 render.py "$@"
