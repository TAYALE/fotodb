from src.fotodb.metadata.xmp import parse_people_tags

SAMPLE_XMP = b"""<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
 <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
  <rdf:Description xmlns:mwg-rs="http://www.metadataworkinggroup.com/schemas/regions/"
                   xmlns:stArea="http://ns.adobe.com/xap/1.0/sType/Area#">
   <mwg-rs:Regions>
    <mwg-rs:RegionList>
     <rdf:Bag>
      <rdf:li>
       <mwg-rs:Name>Alice Smith</mwg-rs:Name>
       <mwg-rs:Area rdf:parseType="Resource">
        <stArea:x>0.25</stArea:x>
        <stArea:y>0.30</stArea:y>
        <stArea:w>0.10</stArea:w>
        <stArea:h>0.12</stArea:h>
       </mwg-rs:Area>
      </rdf:li>
      <rdf:li>
       <mwg-rs:Name>Bob Jones</mwg-rs:Name>
       <mwg-rs:Area rdf:parseType="Resource">
        <stArea:x>0.60</stArea:x>
        <stArea:y>0.35</stArea:y>
        <stArea:w>0.08</stArea:w>
        <stArea:h>0.10</stArea:h>
       </mwg-rs:Area>
      </rdf:li>
     </rdf:Bag>
    </mwg-rs:RegionList>
   </mwg-rs:Regions>
  </rdf:Description>
 </rdf:RDF>
</x:xmpmeta>"""


def test_parse_people_tags():
    people = parse_people_tags(SAMPLE_XMP)
    assert len(people) == 2
    assert people[0].name == "Alice Smith"
    assert people[0].area_x == 0.25
    assert people[0].area_h == 0.12
    assert people[1].name == "Bob Jones"
    assert people[1].area_w == 0.08


def test_parse_people_tags_empty():
    xmp = b"""<?xpacket begin=""?><x:xmpmeta xmlns:x="adobe:ns:meta/">
    <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
    <rdf:Description/>
    </rdf:RDF></x:xmpmeta>"""
    assert parse_people_tags(xmp) == []
