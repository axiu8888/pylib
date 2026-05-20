#!/bin/sh

#cd /opt/app

name=diastimeter-server
echo -e "\n-----------------------------------"
echo "启动 $name"
#dir=/home/znsx/program/$name
dir=$PWD
docker run -d -it --privileged=true --restart=always \
  --network znsxnet --network-alias hsrg-$name \
  -w "/opt/app" \
  -v "/etc/localtime":/etc/localtime:ro \
  -v "$dir/start.sh":/docker-entrypoint.sh \
  -v "$dir/app":/opt/app/ \
  -v "/home/fileData/":/home/fileData/ \
  -v "/home/znsx/":/home/znsx/ \
  --name $name \
  hsrg-python13:v1

