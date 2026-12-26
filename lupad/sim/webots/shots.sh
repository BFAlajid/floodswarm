# sh shots.sh <world folder> <views.json> <out folder> : pictures from inside Webots
export USER=${USER:-webots} LANG=C.UTF-8 LC_ALL=C.UTF-8 LIBGL_ALWAYS_SOFTWARE=1 QTWEBENGINE_DISABLE_SANDBOX=1
sed -E "s#controller \"replay\" controllerArgs \[ ([^]]*) \]#controller \"replay\" controllerArgs [ \1 \"shots=$3\" \"views=$2\" ]#" $1/worlds/${4:-talisay}.wbt > $1/worlds/shots_.wbt
timeout ${5:-550} xvfb-run -a -s "-screen 0 640x480x24" ${WEBOTS_HOME:-/usr/local/webots}/webots --batch --mode=fast --minimize --stdout --stderr $1/worlds/shots_.wbt < /dev/null 2>&1 | grep -v "WARNING\|INFO\|^$"
