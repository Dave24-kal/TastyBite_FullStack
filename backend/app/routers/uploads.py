from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.core.dependencies import get_current_admin
from app.core.uploads import save_food_image
from app.models.user import User


router = APIRouter(prefix="/admin/uploads", tags=["Admin Uploads"])


@router.post("/food-image", status_code=status.HTTP_201_CREATED)
async def upload_food_image(
    file: Annotated[UploadFile, File(description="JPEG, PNG or WebP, max 5 MB")],
    admin: Annotated[User, Depends(get_current_admin)],
):
    """
    Admin: upload a food photo. Returns {"image_url": "/uploads/foods/..."};
    put that value in the food's image_url when creating or editing it.
    """
    return {"image_url": await save_food_image(file)}
