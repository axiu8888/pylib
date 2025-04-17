#!/bin/bash

echo -e "\n-----------------------------------"
name=py-flask
echo "启动 $name"
DIR=/home/znsx/program/$name
#docker run -d -it --privileged=true --restart=always \
#docker run -d -it --privileged=true \
docker run -d -it --privileged=true --restart=always \
  --network znsxnet --network-alias hsrg-$name \
  -v /etc/localtime:/etc/localtime \
  -v $DIR/start.sh:/usr/local/bin/start.sh \
  -v $DIR/:/opt/app/ \
  -v /home/:/home/ \
  --name $name \
  python3.12:v1 /bin/bash -c "start.sh"

