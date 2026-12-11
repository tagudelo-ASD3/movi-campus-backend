"""Tests for FavoriteRepository over an in-memory SQLite database."""

import pytest

from app.models import Favorite, Stop, User
from app.repositories.favorite_repository import FavoriteRepository


@pytest.fixture
def users(session, faker) -> list:
    """Two saved users.

    @param session: in-memory database session.
    @type session: Session
    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: the two users.
    @rtype: list[User]
    """
    saved = [User(name=faker.name(), email=faker.unique.email()) for _ in range(2)]
    session.add_all(saved)
    session.commit()
    return saved


@pytest.fixture
def stops(session, faker) -> list:
    """Four saved stops.

    @param session: in-memory database session.
    @type session: Session
    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: the four stops.
    @rtype: list[Stop]
    """
    saved = [Stop(name=f"{faker.street_name()} {index}", latitude=4.6, longitude=-74.0) for index in range(4)]
    session.add_all(saved)
    session.commit()
    return saved


@pytest.fixture
def repository(session) -> FavoriteRepository:
    """Repository over the in-memory database.

    @param session: in-memory database session.
    @type session: Session
    @return: repository under test.
    @rtype: FavoriteRepository
    """
    return FavoriteRepository(session)


def save(repository, user, origin, destination) -> Favorite:
    """Save one favorite.

    @param repository: repository under test.
    @type repository: FavoriteRepository
    @param user: owner of the favorite.
    @type user: User
    @param origin: origin stop.
    @type origin: Stop
    @param destination: destination stop.
    @type destination: Stop
    @return: the saved favorite.
    @rtype: Favorite
    """
    favorite = Favorite(user_id=user.id, origin_stop_id=origin.id, destination_stop_id=destination.id)
    return repository.create(favorite)


class TestFavoriteRepository:
    """Tests for FavoriteRepository."""

    def test_create_returns_the_favorite_with_its_stops_and_date(self, repository, users, stops):
        """Check that a saved favorite comes back with id, stops and saved_at.

        @param repository: repository under test.
        @type repository: FavoriteRepository
        @param users: saved users.
        @type users: list[User]
        @param stops: saved stops.
        @type stops: list[Stop]
        """
        favorite = save(repository, users[0], stops[0], stops[1])

        assert favorite.id is not None
        assert favorite.origin.name == stops[0].name
        assert favorite.destination.name == stops[1].name
        assert favorite.saved_at is not None

    def test_list_by_user_returns_only_the_user_favorites_newest_first(self, repository, users, stops):
        """Check the owner filter, the order of the list and the count.

        @param repository: repository under test.
        @type repository: FavoriteRepository
        @param users: saved users.
        @type users: list[User]
        @param stops: saved stops.
        @type stops: list[Stop]
        """
        first = save(repository, users[0], stops[0], stops[1])
        second = save(repository, users[0], stops[2], stops[3])
        save(repository, users[1], stops[0], stops[1])

        listed = repository.list_by_user(users[0].id)

        assert [favorite.id for favorite in listed] == [second.id, first.id]
        assert repository.count_by_user(users[0].id) == 2

    def test_find_matches_the_user_origin_and_destination(self, repository, users, stops):
        """Check that find only returns the exact trip of the user, in that direction.

        @param repository: repository under test.
        @type repository: FavoriteRepository
        @param users: saved users.
        @type users: list[User]
        @param stops: saved stops.
        @type stops: list[Stop]
        """
        favorite = save(repository, users[0], stops[0], stops[1])

        assert repository.find(users[0].id, stops[0].id, stops[1].id).id == favorite.id
        assert repository.find(users[0].id, stops[1].id, stops[0].id) is None
        assert repository.find(users[1].id, stops[0].id, stops[1].id) is None

    def test_get_for_user_ignores_favorites_of_other_users(self, repository, users, stops):
        """Check that a user cannot reach the favorite of another user.

        @param repository: repository under test.
        @type repository: FavoriteRepository
        @param users: saved users.
        @type users: list[User]
        @param stops: saved stops.
        @type stops: list[Stop]
        """
        favorite = save(repository, users[0], stops[0], stops[1])

        assert repository.get_for_user(favorite.id, users[0].id).id == favorite.id
        assert repository.get_for_user(favorite.id, users[1].id) is None

    def test_delete_removes_the_favorite(self, repository, users, stops):
        """Check that a deleted favorite is no longer listed.

        @param repository: repository under test.
        @type repository: FavoriteRepository
        @param users: saved users.
        @type users: list[User]
        @param stops: saved stops.
        @type stops: list[Stop]
        """
        favorite = save(repository, users[0], stops[0], stops[1])

        repository.delete(favorite)

        assert repository.list_by_user(users[0].id) == []
