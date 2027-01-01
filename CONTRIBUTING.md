# Contributing to Lateralus

Thank you for your interest in contributing to Lateralus! We appreciate bug reports, feature requests, documentation improvements, and code contributions.

## Development Setup

To set up your local development environment, follow these steps:

1. Clone the repository and navigate into the project directory:
   ```sh
   git clone https://github.com/bad-antics/lateralus-lang.git lateralus
   cd lateralus
   ```

2. Create a virtual environment and install dependencies:
   ```sh
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -e .[dev]
   ```

3. Run the test suite to verify your setup:
   ```sh
   pytest
   ```