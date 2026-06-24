#!/bin/bash

ENV_FILE=.env

fetch_secrets() {
    rm $ENV_FILE
    AWS_SECRET_ID=$1
    echo $AWS_SECRET_ID
    SECRET_DATA=$(aws secretsmanager get-secret-value --secret-id $AWS_SECRET_ID --region us-east-2 |
    jq -r '.SecretString' |
    jq -r 'to_entries|map("\(.key)=\"\(.value|tostring)\"")|.[]')

    SECRET_DATA="${SECRET_DATA/\$PROJECT/$PROJECT}"
    echo -e "$SECRET_DATA" >> $ENV_FILE
}

run() {
    echo $1
    fetch_secrets $1

    source $ENV_FILE
    uvicorn main:app --host 0.0.0.0 --port $PORT
}

run_local() {
    source $ENV_FILE
    nohup uvicorn main:app --reload --host 0.0.0.0 --port $PORT &
}

run_local_test() {
    source $ENV_FILE
    uvicorn main:app --reload --host 0.0.0.0 --port $PORT &
}


if [[ "$1" == "run" ]]; then
    run $2
elif [[ "$1" == "run_local" ]]; then
    run_local 
elif [[ "$1" == "run_local_test" ]]; then
    run_local_test
fi