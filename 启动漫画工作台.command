#!/bin/zsh
cd "${0:A:h}" || exit 1

if ! command -v python3 >/dev/null; then
  print '未找到 Python 3，请先按 README 安装运行环境。'
  read 'reply?按回车关闭…'
  exit 1
fi

# Check the loaded backend revision before reusing this workspace's server.
python3 -m app.launcher
if (( $? != 0 )); then
  print '启动未完成，请查看上方错误。安装依赖：python3 -m pip install -r requirements.txt'
  read 'reply?按回车关闭…'
fi
