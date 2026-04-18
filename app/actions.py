from enum import Enum
from pydantic import BaseModel
from typing import Optional

class ActionType(str, Enum):
    DEPLOY_UNIT = "DEPLOY_UNIT"
    EVACUATE = "EVACUATE"
    REQUEST_AID = "REQUEST_AID"
    ESTABLISH_ICP = "ESTABLISH_ICP"
    REDIRECT_MEDEVAC = "REDIRECT_MEDEVAC"
    DECLARE_SHORTAGE = "DECLARE_SHORTAGE"

class DeployUnitParams(BaseModel):
    zone_x: int
    zone_y: int
    unit_type: str

class EvacuateParams(BaseModel):
    zone_x: int
    zone_y: int

class RequestAidParams(BaseModel):
    agency_type: str

class EstablishICPParams(BaseModel):
    zone_x: int
    zone_y: int

class RedirectMedevacParams(BaseModel):
    zone_x: int
    zone_y: int

class DeclareShortageParams(BaseModel):
    resource_type: str

ACTION_COSTS = {
    ActionType.DEPLOY_UNIT: 10,
    ActionType.EVACUATE: 20,
    ActionType.REQUEST_AID: 30,
    ActionType.ESTABLISH_ICP: 15,
    ActionType.REDIRECT_MEDEVAC: 25,
    ActionType.DECLARE_SHORTAGE: 5,
}
