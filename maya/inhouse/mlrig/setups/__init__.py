"""mlibの標準APIを組み合わせるリグセットアップ。"""

from .ackermannSteering import AckermannSteering
from .aimAxisConversion import AimAxisConversion
from .asymmetricSwingLimit import AsymmetricSwingLimit
from .autoClavicle import AutoClavicle
from .bendCorrection import BendCorrection
from .bodyProportion import BodyProportion
from .bowString import BowString
from .cableSag import CableSag
from .coneReader import ConeReader
from .eyelidFollow import EyelidFollow
from .fkIkChain import FkIkChain
from .footRoll import FootRoll
from .gearTrain import GearTrain
from .universalJoint import UniversalJoint
from .constantVelocityJoint import ConstantVelocityJoint
from .tripodJoint import TripodJoint
from .forearmPronation import ForearmPronation
from .ribBreathing import RibBreathing
from .skirtLegOffset import SkirtLegOffset
from .pumpUp import PumpUp
from .uiSlider import UiSlider
from .treadBelt import TreadBelt
from .rockerRoll import RockerRoll
from .boxRoll import BoxRoll
from .genevaDrive import GenevaDrive
from .camFollower import CamFollower
from .quickReturn import QuickReturn
from .whitworthQuickReturn import WhitworthQuickReturn
from .scotchYoke import ScotchYoke
from .ellipticTrammel import EllipticTrammel
from .oldhamCoupling import OldhamCoupling
from .planetaryGear import PlanetaryGear
from .differentialGear import DifferentialGear
from .peaucellierLinkage import PeaucellierLinkage
from .pantograph import Pantograph
from .rollUpChain import RollUpChain
from .swashplate import Swashplate
from .stewartPlatform import StewartPlatform
from .outlineBank import OutlineBank
from .crankSlider import CrankSlider
from .fourBarLinkage import FourBarLinkage
from .crossedKneeLinkage import CrossedKneeLinkage
from .patellaFollow import PatellaFollow
from .chainNet import ChainNet
from .stickyControl import StickyControl
from .groundTilt import GroundTilt
from .controlShape import ControlShape
from .controlHierarchy import ControlHierarchy
from .hingeIK import HingeIK
from .jawHinge import JawHinge
from .jointHierarchy import JointHierarchy
from .lengthCompensation import LengthCompensation
from .leafJoints import LeafJoints
from .limbPin import LimbPin
from .lipZip import LipZip
from .matrixFollow import MatrixFollow
from .metaSpread import MetaSpread
from .muscleBulge import MuscleBulge
from .noFlipPole import NoFlipPole
from .piston import Piston
from .telescopicCylinder import TelescopicCylinder
from .coilSpring import CoilSpring
from .planarIK import PlanarIK
from .planeCollision import PlaneCollision
from .sphereCollision import SphereCollision
from .capsuleCollision import CapsuleCollision
from .ellipsoidCollision import EllipsoidCollision
from .scapulaGlide import ScapulaGlide
from .boxCollision import BoxCollision
from .torusCollision import TorusCollision
from .poleVectorPlacement import PoleVectorPlacement
from .poseRbf import PoseRbf
from .radialWeights import RadialWeights
from .ribbon import Ribbon
from .slidingFk import SlidingFk
from .rotationFollow import RotationFollow
from .rotationMinimizingFrames import RotationMinimizingFrames
from .scissorLift import ScissorLift
from .umbrella import Umbrella
from .beltDrive import BeltDrive
from .macPhersonStrut import MacPhersonStrut
from .irisDiaphragm import IrisDiaphragm
from .doubleWishbone import DoubleWishbone
from .tieRodSteering import TieRodSteering
from .antiRollBar import AntiRollBar
from .bellCrank import BellCrank
from .comboWeight import ComboWeight
from .rootDirectionLimit import RootDirectionLimit
from .softIK import SoftIK
from .spaceBlend import SpaceBlend
from .cameraAngleReader import CameraAngleReader
from .spaceSwitch import SpaceSwitch
from .splineIK import SplineIK
from .squashBox import SquashBox
from .swingLimit import SwingLimit
from .swingTwist import SwingTwist
from .twistDistribution import TwistDistribution
from .twistLimit import TwistLimit
from .virtualChain import VirtualChain
from .neckHeadSplit import NeckHeadSplit
from .waveChain import WaveChain
from .waveFloat import WaveFloat
from .wheelRoll import WheelRoll
from .centerOfMass import CenterOfMass
from .dollyZoom import DollyZoom
from .overShoulderCamera import OverShoulderCamera
from .liveMirror import LiveMirror
from .eyeHighlight import EyeHighlight
from .unevenGround import UnevenGround
from .hipSwing import HipSwing

__all__ = [
    "AckermannSteering",
    "AimAxisConversion",
    "AsymmetricSwingLimit",
    "AutoClavicle",
    "BendCorrection",
    "BodyProportion",
    "BowString",
    "ConeReader",
    "EyelidFollow",
    "FkIkChain",
    "FootRoll",
    "GearTrain",
    "GenevaDrive",
    "CamFollower",
    "QuickReturn",
    "WhitworthQuickReturn",
    "ScotchYoke",
    "EllipticTrammel",
    "OldhamCoupling",
    "PlanetaryGear",
    "DifferentialGear",
    "PeaucellierLinkage",
    "Pantograph",
    "RollUpChain",
    "Swashplate",
    "StewartPlatform",
    "UniversalJoint",
    "ConstantVelocityJoint",
    "TripodJoint",
    "ForearmPronation",
    "RibBreathing",
    "SkirtLegOffset",
    "PumpUp",
    "UiSlider",
    "TreadBelt",
    "RockerRoll",
    "BoxRoll",
    "OutlineBank",
    "CrankSlider",
    "FourBarLinkage",
    "CrossedKneeLinkage",
    "PatellaFollow",
    "ChainNet",
    "CableSag",
    "LeafJoints",
    "LimbPin",
    "StickyControl",
    "GroundTilt",
    "ControlShape",
    "ControlHierarchy",
    "HingeIK",
    "JawHinge",
    "JointHierarchy",
    "LengthCompensation",
    "LipZip",
    "MatrixFollow",
    "MetaSpread",
    "MuscleBulge",
    "NoFlipPole",
    "Piston",
    "TelescopicCylinder",
    "CoilSpring",
    "PlanarIK",
    "PlaneCollision",
    "SphereCollision",
    "CapsuleCollision",
    "EllipsoidCollision",
    "ScapulaGlide",
    "BoxCollision",
    "TorusCollision",
    "PoleVectorPlacement",
    "PoseRbf",
    "RadialWeights",
    "Ribbon",
    "SlidingFk",
    "RotationFollow",
    "RotationMinimizingFrames",
    "ScissorLift",
    "Umbrella",
    "BeltDrive",
    "MacPhersonStrut",
    "IrisDiaphragm",
    "DoubleWishbone",
    "TieRodSteering",
    "AntiRollBar",
    "BellCrank",
    "ComboWeight",
    "RootDirectionLimit",
    "SoftIK",
    "SpaceBlend",
    "CameraAngleReader",
    "SpaceSwitch",
    "SplineIK",
    "SquashBox",
    "SwingLimit",
    "SwingTwist",
    "TwistDistribution",
    "TwistLimit",
    "VirtualChain",
    "NeckHeadSplit",
    "WaveChain",
    "WaveFloat",
    "WheelRoll",
    "CenterOfMass",
    "DollyZoom",
    "OverShoulderCamera",
    "LiveMirror",
    "EyeHighlight",
    "UnevenGround",
    "HipSwing",
]
