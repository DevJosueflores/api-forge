"""Create the starter database from Python instead of the CLI."""

from api_forge.starter import create_starter_database

if __name__ == "__main__":
    print(create_starter_database("starter.db"))
