Class Dry.Forecast Extends %DeepSee.CubeDefinition [ DependsOn = Dry.Hour ]
{
XData Cube [ XMLNamespace = "http://www.intersystems.com/deepsee" ]
{
<cube xmlns="http://www.intersystems.com/deepsee" name="DryForecast" sourceClass="Dry.Hour">
  <dimension name="Warehouse">
    <hierarchy name="H1"><level name="Site" sourceProperty="Warehouse"/></hierarchy>
  </dimension>
  <dimension name="ForecastHour">
    <hierarchy name="H1"><level name="Starts" sourceProperty="Starts"/></hierarchy>
  </dimension>
  <measure name="Peak" sourceProperty="RH" aggregate="MAX"/>
</cube>
}
}
