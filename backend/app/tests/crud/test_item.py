import pytest
import uuid
from sqlmodel import Session

from app import crud
from app.models import Item, ItemCreate, ItemUpdate, User, UserCreate
from app.tests.utils.utils import random_lower_string
from app.tests.utils.user import create_random_user


def test_create_item(db: Session):
    title = random_lower_string()
    description = random_lower_string()
    owner = create_random_user(db)
    
    item_in = ItemCreate(title=title, description=description)
    item = Item.model_validate(item_in, update={"owner_id": owner.id})
    db.add(item)
    db.commit()
    db.refresh(item)
    
    assert item.title == title
    assert item.description == description
    assert item.owner_id == owner.id
    assert item.id is not None


def test_get_item(db: Session):
    title = random_lower_string()
    description = random_lower_string()
    owner = create_random_user(db)
    
    item_in = ItemCreate(title=title, description=description)
    item = Item.model_validate(item_in, update={"owner_id": owner.id})
    db.add(item)
    db.commit()
    db.refresh(item)
    
    stored_item = db.get(Item, item.id)
    assert stored_item
    assert stored_item.id == item.id
    assert stored_item.title == title
    assert stored_item.description == description
    assert stored_item.owner_id == owner.id


def test_update_item(db: Session):
    title = random_lower_string()
    description = random_lower_string()
    owner = create_random_user(db)
    
    item_in = ItemCreate(title=title, description=description)
    item = Item.model_validate(item_in, update={"owner_id": owner.id})
    db.add(item)
    db.commit()
    db.refresh(item)
    
    new_title = random_lower_string()
    new_description = random_lower_string()
    item_update = ItemUpdate(title=new_title, description=new_description)
    
    update_dict = item_update.model_dump(exclude_unset=True)
    item.sqlmodel_update(update_dict)
    db.add(item)
    db.commit()
    db.refresh(item)
    
    assert item.title == new_title
    assert item.description == new_description
    assert item.owner_id == owner.id


def test_update_item_partial(db: Session):
    title = random_lower_string()
    description = random_lower_string()
    owner = create_random_user(db)
    
    item_in = ItemCreate(title=title, description=description)
    item = Item.model_validate(item_in, update={"owner_id": owner.id})
    db.add(item)
    db.commit()
    db.refresh(item)
    
    new_title = random_lower_string()
    item_update = ItemUpdate(title=new_title)
    
    update_dict = item_update.model_dump(exclude_unset=True)
    item.sqlmodel_update(update_dict)
    db.add(item)
    db.commit()
    db.refresh(item)
    
    assert item.title == new_title
    assert item.description == description


def test_delete_item(db: Session):
    title = random_lower_string()
    description = random_lower_string()
    owner = create_random_user(db)
    
    item_in = ItemCreate(title=title, description=description)
    item = Item.model_validate(item_in, update={"owner_id": owner.id})
    db.add(item)
    db.commit()
    db.refresh(item)
    
    item_id = item.id
    db.delete(item)
    db.commit()
    
    deleted_item = db.get(Item, item_id)
    assert deleted_item is None


def test_item_owner_relationship(db: Session):
    owner = create_random_user(db)
    title = random_lower_string()
    description = random_lower_string()
    
    item_in = ItemCreate(title=title, description=description)
    item = Item.model_validate(item_in, update={"owner_id": owner.id})
    db.add(item)
    db.commit()
    db.refresh(item)
    
    assert item.owner_id == owner.id
    
    stored_owner = db.get(User, owner.id)
    assert stored_owner is not None
    assert stored_owner.id == owner.id


def test_item_create_without_description(db: Session):
    title = random_lower_string()
    owner = create_random_user(db)
    
    item_in = ItemCreate(title=title)
    item = Item.model_validate(item_in, update={"owner_id": owner.id})
    db.add(item)
    db.commit()
    db.refresh(item)
    
    assert item.title == title
    assert item.description is None
    assert item.owner_id == owner.id


def test_item_create_empty_title_validation():
    with pytest.raises(Exception):
        ItemCreate(title="")


def test_item_update_empty_fields(db: Session):
    title = random_lower_string()
    description = random_lower_string()
    owner = create_random_user(db)
    
    item_in = ItemCreate(title=title, description=description)
    item = Item.model_validate(item_in, update={"owner_id": owner.id})
    db.add(item)
    db.commit()
    db.refresh(item)
    
    item_update = ItemUpdate()
    update_dict = item_update.model_dump(exclude_unset=True)
    
    assert len(update_dict) == 0
    
    item.sqlmodel_update(update_dict)
    db.add(item)
    db.commit()
    db.refresh(item)
    
    assert item.title == title
    assert item.description == description


def test_multiple_items_same_owner(db: Session):
    owner = create_random_user(db)
    
    items = []
    for i in range(3):
        title = f"Item {i} - {random_lower_string()}"
        item_in = ItemCreate(title=title)
        item = Item.model_validate(item_in, update={"owner_id": owner.id})
        db.add(item)
        items.append(item)
    
    db.commit()
    
    for item in items:
        db.refresh(item)
        assert item.owner_id == owner.id
        assert item.id is not None
