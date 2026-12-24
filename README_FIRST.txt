WARUNG SELERA JALANAN - QUICK START

1) Open this folder in VS Code.
2) Copy .env.example to .env. Replace DOCKERHUB_USER, STUDENT_ID and MQTT_PASS.
3) Build local images before Docker Hub:
   docker build -t stall-web:1.0.0 ./web
   docker build -t YOUR_DOCKERHUB_USER/stall-fridge-sim:1.0.0 ./fridge-sim
   docker build -t YOUR_DOCKERHUB_USER/stall-delivery-sim:1.0.0 ./delivery-sim
4) For initial local testing, use docker run commands or temporarily change Compose image names to local image tags.
5) Generate the broker password file (PowerShell, from project root):
   docker run --rm -it -v "${PWD}/mosquitto:/mosquitto/config" eclipse-mosquitto:2 mosquitto_passwd -c /mosquitto/config/passwordfile stall
   Enter the same password used in .env.
6) Compose references Docker Hub images and will work after you push all three images.
7) Do not commit or submit .env or mosquitto/passwordfile.

Important: The supplied Compose healthcheck uses the configured MQTT credentials. Validate it with:
   docker compose config
Then:
   docker compose up -d
If broker healthcheck does not pass in your Mosquitto version, inspect:
   docker compose logs broker

The assessment requires evidence screenshots, Docker Hub public repositories/tags, Google Sites pages,
a public HTTPS tunnel, and Task 6 troubleshooting. This project ZIP does not create those external
accounts or evidence automatically.
