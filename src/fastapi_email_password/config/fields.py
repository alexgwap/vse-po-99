from typing import Annotated

from pydantic import Field

PortInt = Annotated[int, Field(gt=0, le=65535)]
