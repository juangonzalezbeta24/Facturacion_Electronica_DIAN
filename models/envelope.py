from .base import BaseModel, Field
from typing import List, Optional

class UBLExtension(BaseModel):
    extension_content: dict = Field(..., description="Contenido de la extensión")

class UBLExtensions(BaseModel):
    ubl_extensions: List[UBLExtension] = Field(..., min_items=1)

class UBLVersion(BaseModel):
    ubl_version_id: str = Field("2.1", description="Versión UBL 2.1")
    customization_id: str = Field("10", description="Personalización DIAN")
    profile_id: str = Field("DIAN 2.1", description="Perfil DIAN")
    profile_execution_id: str = Field("1", description="Ejecución del perfil")