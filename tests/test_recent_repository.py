"""Tests for RecentRepository over an in-memory SQLite database."""

import pytest

from app.models import Recent, Stop, User
from app.repositories.recent_repository import RecentRepository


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
    """Five saved stops.

    @param session: in-memory database session.
    @type session: Session
    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: the five stops.
    @rtype: list[Stop]
    """
    saved = [Stop(name=f"{faker.street_name()} {index}", latitude=4.6, longitude=-74.0) for index in range(5)]
    session.add_all(saved)
    session.commit()
    return saved


@pytest.fixture
def repository(session) -> RecentRepository:
    """Repository over the in-memory database.

    @param session: in-memory database session.
    @type session: Session
    @return: repository under test.
    @rtype: RecentRepository
    """
    return RecentRepository(session)


def record(repository, user, origin, destination, keep=10) -> Recent:
    """Record one search.

    @param repository: repository under test.
    @type repository: RecentRepository
    @param user: owner of the search.
    @type user: User
    @param origin: origin stop.
    @type origin: Stop
    @param destination: destination stop.
    @type destination: Stop
    @param keep: how many searches the user keeps.
    @type keep: int
    @return: the saved search.
    @rtype: Recent
    """
    recent = Recent(user_id=user.id, origin_stop_id=origin.id, destination_stop_id=destination.id)
    return repository.record(recent, keep)


def pairs(recents) -> list:
    """Turn recent trips into (origin id, destination id) pairs.

    @param recents: recent trips.
    @type recents: list[Recent]
    @return: the pairs in the same order.
    @rtype: list[tuple[int, int]]
    """
    return [(recent.origin_stop_id, recent.destination_stop_id) for recent in recents]


class TestRecentRepository:
    """Tests for RecentRepository."""

    def test_lists_the_newest_search_first_with_its_stops(self, repository, users, stops):
        """Check the order of the recent trips and that the stops come loaded.

        @param repository: repository under test.
        @type repository: RecentRepository
        @param users: saved users.
        @type users: list[User]
        @param stops: saved stops.
        @type stops: list[Stop]
        """
        record(repository, users[0], stops[0], stops[1])
        record(repository, users[0], stops[2], stops[3])

        listed = repository.list_by_user(users[0].id, 10)

        assert pairs(listed) == [(stops[2].id, stops[3].id), (stops[0].id, stops[1].id)]
        assert listed[0].origin.name == stops[2].name

    def test_searching_a_trip_again_moves_it_to_the_top_without_repeating_it(self, repository, users, stops):
        """Check that a repeated search is kept once, as the newest.

        @param repository: repository under test.
        @type repository: RecentRepository
        @param users: saved users.
        @type users: list[User]
        @param stops: saved stops.
        @type stops: list[Stop]
        """
        record(repository, users[0], stops[0], stops[1])
        record(repository, users[0], stops[2], stops[3])
        record(repository, users[0], stops[0], stops[1])

        listed = repository.list_by_user(users[0].id, 10)

        assert pairs(listed) == [(stops[0].id, stops[1].id), (stops[2].id, stops[3].id)]

    def test_keeps_only_the_newest_searches_of_the_user(self, repository, users, stops):
        """Check that the oldest searches are deleted past the limit, and only for that user.

        @param repository: repository under test.
        @type repository: RecentRepository
        @param users: saved users.
        @type users: list[User]
        @param stops: saved stops.
        @type stops: list[Stop]
        """
        record(repository, users[1], stops[0], stops[1], keep=2)
        for destination in stops[1:4]:
            record(repository, users[0], stops[0], destination, keep=2)

        assert pairs(repository.list_by_user(users[0].id, 10)) == [
            (stops[0].id, stops[3].id),
            (stops[0].id, stops[2].id),
        ]
        assert len(repository.list_by_user(users[1].id, 10)) == 1

    def test_list_respects_the_limit(self, repository, users, stops):
        """Check that list_by_user returns at most the limit.

        @param repository: repository under test.
        @type repository: RecentRepository
        @param users: saved users.
        @type users: list[User]
        @param stops: saved stops.
        @type stops: list[Stop]
        """
        for destination in stops[1:]:
            record(repository, users[0], stops[0], destination)

        assert len(repository.list_by_user(users[0].id, 3)) == 3
