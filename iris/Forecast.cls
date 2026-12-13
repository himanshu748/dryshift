Class Dry.Forecast Extends %DeepSee.CubeDefinition
{
XData Cube [ XMLNamespace = "http://www.intersystems.com/deepsee" ]
{
<cube xmlns="http://www.intersystems.com/deepsee" name="DryForecast" sourceClass="Dry.Hour">
  <dimension name="Warehouse">
    <hierarchy name="H1"><level name="Site" sourceProperty="Warehouse"/></hierarchy>
  </dimension>
  <measure name="Peak" sourceProperty="RH" aggregate="MAX"/>
</cube>
}
}
