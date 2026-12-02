#!/usr/bin/env python3
"""Pack a built .msapp into a new unmanaged solution zip that imports like a normal export.

usage:
  pack_solution.py <app.msapp> <out dir> --solution ExpenseTracker --solution-name "Expense Tracker"
                   --publisher Contoso --publisher-name "Contoso" --prefix abc [--option-prefix 10000]
                   [--app-name "Expense tracker"] [--description "..."] [--brand "#1F5FAD"] [--icon icon.png]
                   [--version 1.0.0.1] [--logical abc_expensetracker_1a2b3]

Writes <out dir>/<Solution>_<version with underscores>.zip with the same layout as a solution exported from
make.powerapps.com: [Content_Types].xml, solution.xml, customizations.xml,
CanvasApps/<logical>_DocumentUri.msapp and CanvasApps/<logical>_BackgroundImageUri (the app icon).

The canvas app's logical name (<prefix>_<appname>_<5 hex>) is derived from the solution and app name, so it stays
the same between versions and an import updates the same app. Bump --version for every import.
Import: pac solution import --path <zip>, or Solutions > Import solution in make.powerapps.com.

The app has no data sources: connect them in Studio after import, then export the solution from then on
(pac solution export --name <Solution>) and paste screens into it, so connections stay the user's.
"""
import argparse, datetime, hashlib, io, os, re, zipfile
from xml.sax.saxutils import escape

CLIENT = '3.26102.13.0'

ap = argparse.ArgumentParser()
ap.add_argument('msapp'); ap.add_argument('outdir')
ap.add_argument('--solution', required=True, help='solution unique name, no spaces')
ap.add_argument('--solution-name', help='solution display name (default: unique name)')
ap.add_argument('--publisher', required=True, help='publisher unique name')
ap.add_argument('--publisher-name', help='publisher display name (default: unique name)')
ap.add_argument('--prefix', required=True, help='publisher prefix, 2-8 lower-case letters')
ap.add_argument('--option-prefix', type=int, default=10000, help='choice value prefix, 10000-99999')
ap.add_argument('--app-name', help='app display name (default: solution display name)')
ap.add_argument('--description', default='')
ap.add_argument('--brand', default='#1F5FAD', help='app tile colour')
ap.add_argument('--icon', help='app icon PNG (default: brand square with the first letter)')
ap.add_argument('--version', default='1.0.0.1')
ap.add_argument('--logical', help='canvas app logical name (keep it stable between versions)')
a = ap.parse_args()

if not re.fullmatch(r'[a-z]{2,8}', a.prefix):
    ap.error('--prefix must be 2-8 lower-case letters')
if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', a.solution):
    ap.error('--solution must be letters, digits and _ only')
if not re.fullmatch(r'\d+\.\d+\.\d+\.\d+', a.version):
    ap.error('--version must look like 1.0.0.1')
solution_name = a.solution_name or a.solution
publisher_name = a.publisher_name or a.publisher
app_name = a.app_name or solution_name
slug = re.sub(r'[^a-z0-9]', '', app_name.lower())[:40] or 'app'
logical = a.logical or f"{a.prefix}_{slug}_{hashlib.sha1((a.solution + app_name).encode()).hexdigest()[:5]}"
h = a.brand.lstrip('#')
rgb = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
color = f'RGBA({rgb[0]},{rgb[1]},{rgb[2]},1)'


def icon_png():
    if a.icon:
        return open(a.icon, 'rb').read()
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new('RGBA', (500, 500), rgb + (255,))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype('DejaVuSans-Bold.ttf', 260)
    except OSError:
        font = ImageFont.load_default()
    letter = app_name[:1].upper()
    box = d.textbbox((0, 0), letter, font=font)
    d.text(((500 - (box[2] - box[0])) / 2 - box[0], (500 - (box[3] - box[1])) / 2 - box[1]), letter,
           fill=(255, 255, 255, 255), font=font)
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    return buf.getvalue()


ADDRESS = '''        <Address>
          <AddressNumber>{n}</AddressNumber>
          <AddressTypeCode>1</AddressTypeCode>
          <City xsi:nil="true"></City>
          <County xsi:nil="true"></County>
          <Country xsi:nil="true"></Country>
          <Fax xsi:nil="true"></Fax>
          <FreightTermsCode xsi:nil="true"></FreightTermsCode>
          <ImportSequenceNumber xsi:nil="true"></ImportSequenceNumber>
          <Latitude xsi:nil="true"></Latitude>
          <Line1 xsi:nil="true"></Line1>
          <Line2 xsi:nil="true"></Line2>
          <Line3 xsi:nil="true"></Line3>
          <Longitude xsi:nil="true"></Longitude>
          <Name xsi:nil="true"></Name>
          <PostalCode xsi:nil="true"></PostalCode>
          <PostOfficeBox xsi:nil="true"></PostOfficeBox>
          <PrimaryContactName xsi:nil="true"></PrimaryContactName>
          <ShippingMethodCode>1</ShippingMethodCode>
          <StateOrProvince xsi:nil="true"></StateOrProvince>
          <Telephone1 xsi:nil="true"></Telephone1>
          <Telephone2 xsi:nil="true"></Telephone2>
          <Telephone3 xsi:nil="true"></Telephone3>
          <TimeZoneRuleVersionNumber xsi:nil="true"></TimeZoneRuleVersionNumber>
          <UPSZone xsi:nil="true"></UPSZone>
          <UTCOffset xsi:nil="true"></UTCOffset>
          <UTCConversionTimeZoneCode xsi:nil="true"></UTCConversionTimeZoneCode>
        </Address>'''

HEAD = ('<ImportExportXml version="9.2.26102.136" SolutionPackageVersion="9.2" languagecode="1033" generatedBy="CrmLive" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" OrganizationVersion="9.2.26102.136" '
        'OrganizationSchemaType="Standard" CRMServerServiceabilityVersion="9.2.26102.00136">')

solution_xml = f'''{HEAD}
  <SolutionManifest>
    <UniqueName>{a.solution}</UniqueName>
    <LocalizedNames>
      <LocalizedName description="{escape(solution_name)}" languagecode="1033" />
    </LocalizedNames>
    <Descriptions>
      <Description description="{escape(a.description)}" languagecode="1033" />
    </Descriptions>
    <Version>{a.version}</Version>
    <Managed>0</Managed>
    <Publisher>
      <UniqueName>{a.publisher}</UniqueName>
      <LocalizedNames>
        <LocalizedName description="{escape(publisher_name)}" languagecode="1033" />
      </LocalizedNames>
      <Descriptions />
      <EMailAddress xsi:nil="true"></EMailAddress>
      <SupportingWebsiteUrl xsi:nil="true"></SupportingWebsiteUrl>
      <CustomizationPrefix>{a.prefix}</CustomizationPrefix>
      <CustomizationOptionValuePrefix>{a.option_prefix}</CustomizationOptionValuePrefix>
      <Addresses>
{ADDRESS.format(n=1)}
{ADDRESS.format(n=2)}
      </Addresses>
    </Publisher>
    <RootComponents>
      <RootComponent type="300" schemaName="{logical}" behavior="0" />
    </RootComponents>
    <MissingDependencies />
  </SolutionManifest>
</ImportExportXml>
'''

now = datetime.datetime.now(datetime.timezone.utc)
tags = ('{"primaryDeviceWidth":"1366","primaryDeviceHeight":"768","supportsPortrait":"true","supportsLandscape":"true",'
        '"primaryFormFactor":"Tablet","showStatusBar":"false","publisherVersion":"3.26102.13","minimumRequiredApiVersion":"2.2.0",'
        '"hasComponent":"false","hasUnlockedComponent":"false","isUnifiedRootApp":"false","m365CopilotSettingValue":"0",'
        f'"sienaVersion":"{now.strftime("%Y%m%dT%H%M%SZ")}-{CLIENT}"}}')
customizations_xml = f'''<ImportExportXml xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" OrganizationVersion="9.2.26102.136" OrganizationSchemaType="Standard" CRMServerServiceabilityVersion="9.2.26102.00136">
  <Entities></Entities>
  <Roles></Roles>
  <Workflows></Workflows>
  <FieldSecurityProfiles></FieldSecurityProfiles>
  <Templates />
  <EntityMaps />
  <EntityRelationships />
  <OrganizationSettings />
  <optionsets />
  <CustomControls />
  <CanvasApps>
    <CanvasApp>
      <Name>{logical}</Name>
      <AppVersion>{now.strftime('%Y-%m-%dT%H:%M:%SZ')}</AppVersion>
      <Status>Ready</Status>
      <CreatedByClientVersion>{CLIENT}</CreatedByClientVersion>
      <MinClientVersion>{CLIENT}</MinClientVersion>
      <Tags>{escape(tags)}</Tags>
      <IsCdsUpgraded>0</IsCdsUpgraded>
      <GalleryItemId xsi:nil="true"></GalleryItemId>
      <BackgroundColor>{color}</BackgroundColor>
      <DisplayName>{escape(app_name)}</DisplayName>
      <Description>{escape(a.description)}</Description>
      <CommitMessage xsi:nil="true"></CommitMessage>
      <Publisher></Publisher>
      <AuthorizationReferences>[]</AuthorizationReferences>
      <ConnectionReferences>{{}}</ConnectionReferences>
      <DatabaseReferences>{{}}</DatabaseReferences>
      <AppComponents>[]</AppComponents>
      <AppComponentDependencies>[]</AppComponentDependencies>
      <CanConsumeAppPass>1</CanConsumeAppPass>
      <CanvasAppType>0</CanvasAppType>
      <BypassConsent>0</BypassConsent>
      <AdminControlBypassConsent>0</AdminControlBypassConsent>
      <EmbeddedApp xsi:nil="true"></EmbeddedApp>
      <IntroducedVersion>1.0</IntroducedVersion>
      <CdsDependencies>{{"cdsdependencies":[]}}</CdsDependencies>
      <IsCustomizable>1</IsCustomizable>
      <BackgroundImageUri>/CanvasApps/{logical}_BackgroundImageUri</BackgroundImageUri>
      <DocumentUri>/CanvasApps/{logical}_DocumentUri.msapp</DocumentUri>
    </CanvasApp>
  </CanvasApps>
  <Languages>
    <Language>1033</Language>
  </Languages>
</ImportExportXml>
'''

content_types = ('<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                 '<Default Extension="xml" ContentType="application/octet-stream" />'
                 '<Default Extension="msapp" ContentType="application/octet-stream" />'
                 f'<Override PartName="/CanvasApps/{logical}_BackgroundImageUri" ContentType="application/octet-stream" />'
                 '</Types>')

BOM = '﻿'
os.makedirs(a.outdir, exist_ok=True)
out = os.path.join(a.outdir, f"{a.solution}_{a.version.replace('.', '_')}.zip")
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('customizations.xml', BOM + customizations_xml)
    z.writestr('solution.xml', BOM + solution_xml)
    z.writestr(f'CanvasApps/{logical}_BackgroundImageUri', icon_png())
    z.write(a.msapp, f'CanvasApps/{logical}_DocumentUri.msapp')
    z.writestr('[Content_Types].xml', BOM + content_types)
print(f'written {out} ({os.path.getsize(out)} bytes)')
print(f'app logical name {logical} (pass --logical {logical} next time to keep it explicit)')
print(f'import: pac solution import --path "{out}"')
