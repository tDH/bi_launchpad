from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from abi_launchpad.auth.session import CurrentUser, current_user
from abi_launchpad.dependencies import get_session
from abi_launchpad.repositories.documents import list_documents

router = APIRouter(prefix="/api/documents", tags=["documents"])


class DocumentOut(BaseModel):
    doc_id: str
    report_id: str
    report_name: str
    workspace_id: str
    workspace_name: str
    document_name: str
    sharepoint_url: str
    doc_type: str
    modified_at: str


class DocumentsResponse(BaseModel):
    documents: list[DocumentOut]


@router.get("", response_model=DocumentsResponse)
async def get_documents(
    report_id: UUID | None = Query(None),
    _user: CurrentUser = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> DocumentsResponse:
    rows = await list_documents(session, report_id=report_id)
    return DocumentsResponse(
        documents=[
            DocumentOut(
                doc_id=str(doc.doc_id),
                report_id=str(doc.report_id),
                report_name=cat.report_name,
                workspace_id=str(cat.workspace_id),
                workspace_name=cat.workspace_name,
                document_name=doc.document_name,
                sharepoint_url=doc.sharepoint_url,
                doc_type=doc.doc_type,
                modified_at=doc.modified_at.isoformat(),
            )
            for doc, cat in rows
        ]
    )
