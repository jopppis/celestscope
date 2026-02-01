# Monitoring Definitions Guide

## Overview

CelestScope uses monitoring definitions to analyze satellite imagery and detect events or conditions in your Areas of Interest (AOIs). There are three types of monitoring:

1. **AI Monitoring Types** - Pre-configured AI detection tasks with fixed prompts
2. **Natural Language Monitoring** - Flexible, user-defined AI monitoring conditions
3. **Image Only Monitoring** - Receive images without AI analysis for manual review

## Monitoring Types

### AI Monitoring Types

These monitoring types use AI to analyze imagery with fixed detection logic:

#### Predefined Types

These AI monitoring types have fixed detection logic and cannot be customized:

#### Snow Detection
Detects the presence of snow or ice cover in the monitored area. Useful for:
- Winter road monitoring
- Avalanche risk assessment
- Seasonal snow cover tracking
- Glacier monitoring

#### Wildfire Detection
Detects signs of active wildfires, smoke plumes, fire damage, or burned areas. Useful for:
- Early wildfire detection
- Fire damage assessment
- Smoke plume tracking
- Post-fire recovery monitoring

#### Deforestation Detection
Detects forest clearing, logging operations, or significant vegetation loss. Useful for:
- Illegal logging detection
- Forest management monitoring
- Land use change tracking
- Conservation area protection

#### Military Buildup Detection
Detects military vehicles, equipment, encampments, or troop concentrations. Useful for:
- Security monitoring
- Border surveillance
- Conflict zone observation
- Military activity tracking

#### Natural Language Monitoring

For custom detection needs, use Natural Language monitoring type. You provide a description of what you want to detect, and the AI will analyze imagery based on your definition.

### Image Only Monitoring (Non-AI)

Receive satellite images directly without AI analysis. Perfect for:

- Manual visual inspection
- Building an image archive
- Simple change detection by eye
- Lower-cost monitoring

Cloud cover filtering still applies. You will receive notifications for every new image that passes your cloud cover threshold. This type does not require a monitoring definition.

## Writing Natural Language Definitions

### Best Practices

1. **Be Specific**: Clearly describe what you're looking for
   - Good: "Detect new construction activity, including excavation, building foundations, or heavy machinery"
   - Bad: "Look for changes"

2. **Include Visual Cues**: Describe what the condition looks like in satellite imagery
   - Good: "Detect flooding by looking for water coverage in normally dry areas, darkened terrain, or submerged structures"
   - Bad: "Detect flooding"

3. **Set Clear Criteria**: Define when an alert should trigger
   - Good: "Alert if more than 20% of the agricultural field shows signs of crop failure (brown/dead vegetation) compared to surrounding healthy fields"
   - Bad: "Watch the crops"

4. **Consider Image Resolution**: Remember you're working with satellite imagery
   - Good: "Detect large vehicle parking areas or truck concentrations"
   - Bad: "Count individual cars in the parking lot"

### Examples

#### Construction Monitoring

```text
Detect new construction activity in the monitored area. Look for excavation work,
building foundations, construction equipment, material stockpiles, or newly cleared
land. Alert if any construction activity is visible.
```

#### Agricultural Monitoring

```text
Monitor crop health in agricultural fields. Alert if there are visible signs of
crop stress, disease, or failure such as browning, patchy growth, or significant
differences from surrounding healthy vegetation.
```

#### Water Body Monitoring

```text
Detect changes in water levels of the reservoir. Look for shoreline changes,
exposed mudflats, or increased water coverage. Alert if the water level appears
significantly different from normal conditions.
```

#### Urban Development

```text
Detect expansion of urban areas or new settlements. Look for new roads, building
clusters, cleared land for development, or infrastructure construction. Alert if
new development is visible.
```

#### Infrastructure Monitoring

```text
Monitor the dam structure for visible damage or changes. Alert if there are signs
of cracks, structural deformation, water leakage, or any unusual changes to the
dam's appearance.
```

#### Environmental Change

```text
Detect coastal erosion or shoreline changes. Look for loss of beach area, cliff
retreat, vegetation loss near the coast, or changes in the shoreline position.
Alert if significant erosion is visible.
```

## Validation Rules

### Natural Language Type

- **Required**: `monitoring_definition` field must be provided
- **Length**: 10-2000 characters
- **Content**: Cannot be empty or only whitespace
- **Purpose**: Describe what to monitor and when to alert

### Predefined AI Types

- **Not Allowed**: `monitoring_definition` field should be empty/None
- **Fixed Logic**: Detection logic is predefined and cannot be modified

### Image Only Type

- **Not Allowed**: `monitoring_definition` field should be empty/None
- **No AI Analysis**: Images are sent directly without interpretation

## Technical Details

### How Monitoring Works

For AI monitoring types (predefined and natural language):

1. **Image Acquisition**: CelestScope fetches Sentinel-2 satellite imagery for your AOI
2. **Image Processing**: Images are preprocessed (cloud masking, clipping to AOI)
3. **LLM Analysis**: The monitoring definition is used to prompt an AI vision model
4. **Interpretation**: The AI analyzes the image and determines if the condition is met
5. **Alert**: If the condition is met with sufficient confidence, an alert is triggered

For Image Only monitoring:

1. **Image Acquisition**: CelestScope fetches Sentinel-2 satellite imagery for your AOI
2. **Image Processing**: Images are preprocessed (cloud masking, clipping to AOI)
3. **Notification**: If cloud cover is below your threshold, you receive a notification with the image

### Monitoring Definition in Prompts

For Natural Language monitoring, your definition is injected into the analysis prompt possibly like this:

```text
You are analyzing a satellite image to provide a vital alerting service whenever
the MONITORING CONDITION is met. The area to analyze is highlighted on the image
with a magenta polygon. Judge the monitoring condition inside the area of interest.

The MONITORING CONDITION: [Your monitoring definition here]

Image Metadata:
- Date: 2024-01-15T10:30:00Z
- Cloud cover percentage: 5%

Analyze the image and provide your response with:
1. interpretation: A detailed interpretation of what you observe in the image.
2. alert: Whether the MONITORING CONDITION is met (true) or not (false)
3. confidence: Your confidence level (0.0-1.0) in this assessment
```

For predefined types, the fixed prompt replaces `[Your monitoring definition here]`.

## Limitations

- **Resolution**: Sentinel-2 imagery has 10m resolution. Very small objects may not be detectable.
- **Cloud Cover**: Heavy cloud cover can obscure the ground and prevent accurate analysis.
- **Frequency**: Sentinel-2 revisit time is approximately 3.9 days (global average).
- **Context**: The AI only sees a single image at a time. For change detection, it relies on its understanding of what's "normal" for the landscape type.
- **Changes**: In the future AI might be able to see some amount of older pictures for change detection.

## FAQ

**Q: Can I use the same monitoring type with different definitions?**
A: Yes, for Natural Language monitoring. Create multiple monitoring instances with different `monitoring_definition` values. Predefined types always use the same detection logic.

**Q: How specific should my natural language definition be?**
A: More specific is better. Include visual cues, thresholds, and clear criteria for when to alert.

**Q: Can I combine multiple conditions?**
A: Yes, in Natural Language monitoring. For example: "Alert if there are signs of flooding OR infrastructure damage in the area."

**Q: What happens if my definition is ambiguous?**
A: The AI will do its best to interpret your definition, but results may be inconsistent. Clear, specific definitions produce better results.

**Q: Can I modify predefined monitoring types?**
A: No, predefined types have fixed detection logic and cannot be customized. Use Natural Language monitoring for custom needs.
