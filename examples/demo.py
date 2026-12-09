"""Create the demo database from Python instead of the CLI."""

from api_forge.demo import create_demo_database

if __name__ == "__main__":
    print(create_demo_database("demo.db"))
