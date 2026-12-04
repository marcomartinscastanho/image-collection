from collections import Counter

import pytest
from pytest_mock import MockerFixture

from pictures.models import Collection, Picture, Tag
from pictures.services import tag_recommendation


@pytest.mark.django_db
class TestGetCollectionTagScores:
    def test_counts_tags_from_other_pictures_in_same_collection(self, picture_factory, collection_factory, tag_factory):
        collection: Collection = collection_factory()
        picture: Picture = picture_factory(collection=collection)
        tag_a: Tag = tag_factory(name="portrait")
        tag_b: Tag = tag_factory(name="fashion")
        tag_c: Tag = tag_factory(name="editorial")
        first: Picture = picture_factory(collection=collection)
        first.tags.add(tag_a, tag_b)
        second: Picture = picture_factory(collection=collection)
        second.tags.add(tag_a, tag_c)
        # A picture without tags should not contribute anything.
        picture_factory(collection=collection)
        # A picture in another collection should not contribute.
        other_collection: Collection = collection_factory(author=collection.author)
        other_picture: Picture = picture_factory(collection=other_collection)
        other_picture.tags.add(tag_c)
        assert tag_recommendation.get_collection_tag_scores(picture) == Counter(
            {"portrait": 2, "fashion": 1, "editorial": 1}
        )

    def test_returns_empty_counter_when_no_other_pictures_have_tags(self, picture: Picture):
        assert tag_recommendation.get_collection_tag_scores(picture) == Counter()


@pytest.mark.django_db
class TestGetAuthorTagScores:
    def test_counts_tags_from_other_collections_by_same_author(self, picture_factory, collection_factory, tag_factory):
        collection: Collection = picture_factory().collection
        picture: Picture = picture_factory(collection=collection)
        tag_a: Tag = tag_factory(name="portrait")
        tag_b: Tag = tag_factory(name="fashion")
        tag_c: Tag = tag_factory(name="editorial")
        # Same collection: excluded.
        same_collection_picture: Picture = picture_factory(collection=collection)
        same_collection_picture.tags.add(tag_c)
        # Different collections, same author: included.
        other_collection: Collection = collection_factory(author=collection.author)
        first: Picture = picture_factory(collection=other_collection)
        first.tags.add(tag_a, tag_b)
        second: Picture = picture_factory(collection=other_collection)
        second.tags.add(tag_a)
        # Different author: excluded.
        another_collection: Collection = collection_factory()
        another_picture: Picture = picture_factory(collection=another_collection)
        another_picture.tags.add(tag_c)
        assert tag_recommendation.get_author_tag_scores(picture) == Counter({"portrait": 2, "fashion": 1})

    def test_returns_empty_counter_when_author_has_no_other_collections(self, picture: Picture):
        assert tag_recommendation.get_author_tag_scores(picture) == Counter()


@pytest.mark.django_db
class TestGetSharedTagScores:
    def test_counts_other_tags_from_pictures_sharing_at_least_one_tag(self, picture_factory, tag_factory):
        picture: Picture = picture_factory()
        portrait: Tag = tag_factory(name="portrait")
        fashion: Tag = tag_factory(name="fashion")
        editorial: Tag = tag_factory(name="editorial")
        studio: Tag = tag_factory(name="studio")
        picture.tags.add(portrait, fashion)
        # Shares both tags. Editorial should only count once.
        first: Picture = picture_factory()
        first.tags.add(portrait, fashion, editorial)
        # Shares portrait.
        second: Picture = picture_factory()
        second.tags.add(portrait, editorial, studio)
        # Shares fashion.
        third: Picture = picture_factory()
        third.tags.add(fashion, studio)
        # Doesn't share any tags.
        unrelated: Picture = picture_factory()
        unrelated.tags.add(studio)
        assert tag_recommendation.get_shared_tag_scores(picture) == Counter({"editorial": 2, "studio": 2})

    def test_does_not_count_existing_tags(self, picture_factory, tag_factory):
        picture: Picture = picture_factory()
        portrait = tag_factory(name="portrait")
        fashion: Tag = tag_factory(name="fashion")
        picture.tags.add(portrait)
        other_picture: Picture = picture_factory()
        other_picture.tags.add(portrait, fashion)
        assert tag_recommendation.get_shared_tag_scores(picture) == Counter({"fashion": 1})

    def test_returns_empty_counter_when_picture_has_no_tags(self, picture_factory, tag_factory):
        picture: Picture = picture_factory()
        tag: Tag = tag_factory(name="portrait")
        other_picture: Picture = picture_factory()
        other_picture.tags.add(tag)
        assert tag_recommendation.get_shared_tag_scores(picture) == Counter()

    def test_returns_empty_counter_when_no_pictures_share_tags(self, picture_factory, tag_factory):
        picture: Picture = picture_factory()
        other_picture: Picture = picture_factory()
        picture.tags.add(tag_factory(name="portrait"))
        other_picture.tags.add(tag_factory(name="fashion"))
        assert tag_recommendation.get_shared_tag_scores(picture) == Counter()


@pytest.mark.django_db
class TestRecommendTags:
    def test_returns_empty_list_when_limit_is_zero_or_negative(self, picture: Picture, mocker: MockerFixture):
        collection_scores = mocker.patch("pictures.services.tag_recommendation.get_collection_tag_scores")
        author_scores = mocker.patch("pictures.services.tag_recommendation.get_author_tag_scores")
        shared_scores = mocker.patch("pictures.services.tag_recommendation.get_shared_tag_scores")
        for limit in (0, -1):
            assert tag_recommendation.recommend_tags(picture, limit) == []
        collection_scores.assert_not_called()
        author_scores.assert_not_called()
        shared_scores.assert_not_called()

    def test_ranks_tags_by_criterion_priority(self, picture: Picture, tag_factory, mocker: MockerFixture):
        collection_tag: Tag = tag_factory(name="collection")
        author_tag: Tag = tag_factory(name="author")
        shared_tag: Tag = tag_factory(name="shared")
        mocker.patch(
            "pictures.services.tag_recommendation.get_collection_tag_scores", return_value=Counter({"collection": 1})
        )
        mocker.patch(
            "pictures.services.tag_recommendation.get_author_tag_scores", return_value=Counter({"author": 100})
        )
        mocker.patch(
            "pictures.services.tag_recommendation.get_shared_tag_scores", return_value=Counter({"shared": 1000})
        )
        result = tag_recommendation.recommend_tags(picture)
        assert result == [collection_tag, author_tag, shared_tag]

    def test_accumulates_scores_for_tags_across_criteria(self, picture: Picture, tag_factory, mocker: MockerFixture):
        first: Tag = tag_factory(name="first")
        second: Tag = tag_factory(name="second")
        mocker.patch(
            "pictures.services.tag_recommendation.get_collection_tag_scores", return_value=Counter({"first": 1})
        )
        mocker.patch(
            "pictures.services.tag_recommendation.get_author_tag_scores",
            return_value=Counter({"second": 1, "first": 2}),
        )
        mocker.patch("pictures.services.tag_recommendation.get_shared_tag_scores", return_value=Counter({"second": 3}))
        result = tag_recommendation.recommend_tags(picture)
        # First has (1, 2, 0), second has (0, 1, 3).
        assert result == [first, second]

    def test_does_not_recommend_existing_tags(self, picture: Picture, tag_factory, mocker: MockerFixture):
        existing_tag: Tag = tag_factory(name="portrait")
        recommended_tag: Tag = tag_factory(name="fashion")
        picture.tags.add(existing_tag)
        mocker.patch(
            "pictures.services.tag_recommendation.get_collection_tag_scores",
            return_value=Counter({"portrait": 10, "fashion": 1}),
        )
        mocker.patch("pictures.services.tag_recommendation.get_author_tag_scores", return_value=Counter())
        mocker.patch("pictures.services.tag_recommendation.get_shared_tag_scores", return_value=Counter())
        assert tag_recommendation.recommend_tags(picture) == [recommended_tag]

    @pytest.mark.parametrize("limit", [1, 2, 3])
    def test_respects_limit(self, picture: Picture, tag_factory, mocker: MockerFixture, limit):
        tags: list[Tag] = [tag_factory(name=f"tag_{index}") for index in range(4)]
        mocker.patch(
            "pictures.services.tag_recommendation.get_collection_tag_scores",
            return_value=Counter({tag.name: 4 - index for index, tag in enumerate(tags)}),
        )
        mocker.patch("pictures.services.tag_recommendation.get_author_tag_scores", return_value=Counter())
        mocker.patch("pictures.services.tag_recommendation.get_shared_tag_scores", return_value=Counter())
        assert tag_recommendation.recommend_tags(picture, limit) == tags[:limit]

    def test_returns_fewer_than_limit_when_not_enough_recommendations(
        self, picture: Picture, tag_factory, mocker: MockerFixture
    ):
        tag: Tag = tag_factory(name="portrait")
        mocker.patch(
            "pictures.services.tag_recommendation.get_collection_tag_scores", return_value=Counter({"portrait": 1})
        )
        mocker.patch("pictures.services.tag_recommendation.get_author_tag_scores", return_value=Counter())
        mocker.patch("pictures.services.tag_recommendation.get_shared_tag_scores", return_value=Counter())
        assert tag_recommendation.recommend_tags(picture, limit=4) == [tag]

    def test_returns_empty_list_when_no_criteria_produce_scores(self, picture: Picture, mocker: MockerFixture):
        mocker.patch("pictures.services.tag_recommendation.get_collection_tag_scores", return_value=Counter())
        mocker.patch("pictures.services.tag_recommendation.get_author_tag_scores", return_value=Counter())
        mocker.patch("pictures.services.tag_recommendation.get_shared_tag_scores", return_value=Counter())
        assert tag_recommendation.recommend_tags(picture) == []
