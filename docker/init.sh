#!/bin/bash

echo -e "\n-----------------------------------"
name=py-server
echo "启动 $name"
DIR=$PWD
#DIR=/home/znsx/program/$name
docker run -d -it --privileged=true --restart=always \
  --network znsxnet --network-alias hsrg-$name \
  -v "/etc/localtime":/etc/localtime:ro \
  -v "$DIR/start.sh":/docker-entrypoint.sh \
  -v "$DIR/":/opt/app/ \
  --name $name \
  hsrg-python:13

