# Event Simulator

This service simulates the generation of sim network events and sends them to a Kafka topic. It reads event data from a CSV file and produces messages to a Kafka topic at a configurable rate.

## Setup

### Environment

Setup a new virtual environment and activate it:

```bash
python -m venv venv
# source venv/bin/activate  # On Linux/MacOS
# or
# venv\Scripts\activate  # On Windows
```

The service requires the following environment variables to be set:

- `KAFKA_BROKER`: The Kafka broker address (default: `localhost:9092`)
- `KAFKA_TOPIC`: The Kafka topic to send messages to

You can set these variables in a `.env` file in the root of the project as per the `.env.example` file.

### Dependencies

Use the `requirements.txt` file to install the necessary dependencies:

```bash
pip install -r requirements.txt
```

## Usage

To run the simulator, use the following command:

```bash
python simulator.py <csv_path> [rate]
```

- `<csv_path>` is the path to the CSV file containing event data.
- `[rate]` is the number of messages to send per second (optional, default: 50).
