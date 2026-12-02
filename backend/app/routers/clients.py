from fastapi import APIRouter, Depends, HTTPException
import re
from sqlalchemy import select
from ..db import get_db
from ..models import Client, Contact
from ..schemas import ClientCreateInput, ClientUpdate, ContactInput
from ..security import current_user, require
from ..repository import client_search_text, normalize, row, cases_list, get_case, case_detail
from ..deletion import require_admin, preview_client, delete_client, retry_file_cleanup
from fastapi import BackgroundTasks
from pydantic import BaseModel


class ClientDeleteConfirmation(BaseModel):
    preview: dict
    confirmation: str
    include_cases: bool = False

router = APIRouter(prefix='/api/clients', tags=['Clientes'])


@router.get('/{client_id}/delete-preview')
def client_delete_preview(client_id: int, user=Depends(current_user), db=Depends(get_db, scope='function')):
    require_admin(user)
    client = db.get(Client, client_id)
    if not client: raise HTTPException(404, 'El cliente ya no existe')
    return preview_client(db, client)


@router.post('/{client_id}/delete-definitively')
def client_delete_confirm(client_id: int, data: ClientDeleteConfirmation, background: BackgroundTasks, user=Depends(current_user), db=Depends(get_db, scope='function')):
    require_admin(user)
    if data.confirmation.strip().casefold() != 'comgraf':
        raise HTTPException(422, 'Para confirmar la eliminación definitiva, escribe comgraf')
    delete_client(db, user, client_id, data.preview, data.include_cases)
    background.add_task(retry_file_cleanup)
    return {'deleted': True}


def validate_rtn(value: str):
    if value and re.fullmatch(r'[0-9]{14}', value) is None:
        raise HTTPException(422, 'El RTN debe contener exactamente 14 dígitos.')


@router.get('')
def clients(q: str = '', user=Depends(current_user), db=Depends(get_db, scope='function')):
    require(db, user, 'clients')
    query = select(Client).order_by(Client.name)
    if q: query = query.where(Client.search_text.contains(normalize(q)))
    return [row(c, ('search_text',)) for c in db.scalars(query)]


@router.post('', status_code=201)
def create_client(data: ClientCreateInput, user=Depends(current_user), db=Depends(get_db, scope='function')):
    require(db, user, 'clients')
    validate_rtn(data.rtn)
    contact_data = data.contact
    client = Client(**data.model_dump(exclude={'contact'}))
    client.search_text = client_search_text(client)
    db.add(client)
    db.flush()
    if contact_data:
        contact = Contact(client_id=client.id, **contact_data.model_dump())
        db.add(contact)
        client.search_text = client_search_text(client, [contact])
    return row(client, ('search_text',))


@router.get('/{client_id}/contacts')
def contacts(client_id: int, user=Depends(current_user), db=Depends(get_db, scope='function')):
    require(db, user, 'clients')
    if not db.get(Client, client_id): raise HTTPException(404, 'Cliente no encontrado')
    return [row(c) for c in db.scalars(select(Contact).where(Contact.client_id == client_id).order_by(Contact.name))]


@router.get('/{client_id}')
def profile(client_id: int, user=Depends(current_user), db=Depends(get_db, scope='function')):
    require(db, user, 'clients')
    client = db.get(Client, client_id)
    if not client: raise HTTPException(404, 'Cliente no encontrado')
    cases = cases_list(db, user, {'view': 'all', 'client_id': client_id}, paginated=False)
    return {**row(client, ('search_text',)), 'contacts': [row(c) for c in db.scalars(select(Contact).where(Contact.client_id == client_id))],
            'cases': [case_detail(db, user, get_case(db, user, c['id'])) for c in cases]}


@router.put('/{client_id}')
def update(client_id: int, data: ClientUpdate, user=Depends(current_user), db=Depends(get_db, scope='function')):
    require(db, user, 'clients')
    client = db.scalar(select(Client).where(Client.id == client_id).with_for_update())
    if not client: raise HTTPException(404, 'Cliente no encontrado')
    if client.version != data.version: raise HTTPException(409, 'El cliente cambió; actualiza su perfil')
    if data.rtn != client.rtn:
        validate_rtn(data.rtn)
    for key, value in data.model_dump(exclude={'version'}).items(): setattr(client, key, value)
    client.version += 1
    client.search_text = client_search_text(client, db.scalars(select(Contact).where(Contact.client_id == client_id)))
    return row(client, ('search_text',))


@router.post('/{client_id}/contacts', status_code=201)
def contact(client_id: int, data: ContactInput, user=Depends(current_user), db=Depends(get_db, scope='function')):
    require(db, user, 'clients')
    client = db.scalar(select(Client).where(Client.id == client_id).with_for_update())
    if not client: raise HTTPException(404, 'Cliente no encontrado')
    contact = Contact(client_id=client_id, **data.model_dump())
    db.add(contact)
    db.flush()
    client.search_text = client_search_text(client, db.scalars(select(Contact).where(Contact.client_id == client_id)))
    client.version += 1
    return row(contact)
