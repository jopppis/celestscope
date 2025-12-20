"""Integration tests for scene processing service with mocked data."""

import pytest
from sqlmodel import Session, select

from skyglass_backend.constants import (
    PLANETARY_COMPUTER_S2_COLLECTION,
    PLANETARY_COMPUTER_STAC_API_URL,
)
from skyglass_backend.models import (
    Image,
    Interpretation,
    Monitoring,
    MonitoringAOI,
    Scene,
)
from skyglass_backend.services import (
    InterpretationService,
    SceneProcessingService,
    STACClient,
    llm,
)


@pytest.mark.skip(reason="Manual test - run with --run-skipped")
def test_real_full_workflow(
    db_session: Session,
    test_monitoring: Monitoring,
):
    """Test scene processing with real data and store in real bucket.

    This test is meant to be a simple interface to test accessing files from
    STAC. It is not meant as a proper test that runs with other normal tests.
    """
    stac_client = STACClient(
        api_url=PLANETARY_COMPUTER_STAC_API_URL,
        collection_id=PLANETARY_COMPUTER_S2_COLLECTION,
    )
    stac_image_create = stac_client.get_item_by_id(
        "S2A_MSIL2A_20250620T100041_R122_T35VLG_20250620T114316"
    )
    stac_image = Image.model_validate(stac_image_create)
    db_session.add(stac_image)

    scene_processing_service = SceneProcessingService()

    monitoring_geom_wkt = "POLYGON ((23.7821245027098378 60.20943691842237655, 23.80852194672645084 60.20972700022475266, 23.80933417577311673 60.19238010844241415, 23.77400221224318955 60.19046556854669916, 23.7821245027098378 60.20943691842237655))"
    aoi = MonitoringAOI(
        monitoring_id=test_monitoring.id,
        name="Test AOI",
        geometry=monitoring_geom_wkt,
    )
    db_session.add(aoi)
    db_session.flush()
    db_session.refresh(aoi)

    scene = Scene(
        image_id=stac_image.id,
        monitoring_aoi_id=aoi.id,
    )
    db_session.add(scene)
    db_session.flush()

    scene_processing_service.process_scene(
        db_session, monitoring=test_monitoring, scene=scene
    )

    interpretation_service = InterpretationService(
        llm_provider=llm.AnthropicLLMProvider(),
        storage_bucket="test-bucket",
    )

    # Run interpretation
    interpretation = interpretation_service.interpret_scene(db_session, scene)

    # Verify interpretation was created and persisted
    assert interpretation is not None
    assert interpretation.scene.id == scene.id
    assert interpretation.interpretation_text
    assert interpretation.alert_triggered == False
    assert interpretation.confidence > 0.75

    # Verify we can query interpretation from database
    db_interpretation = db_session.exec(
        select(Interpretation).where(Interpretation.id == interpretation.id)
    ).first()

    assert db_interpretation is not None
    assert db_interpretation.scene.id == scene.id
    assert db_interpretation.interpretation_text == interpretation.interpretation_text

    # Verify relationships
    assert db_interpretation.scene.image.product_id == scene.image.product_id
    assert (
        db_interpretation.scene.monitoring_aoi.monitoring.name == test_monitoring.name
    )
