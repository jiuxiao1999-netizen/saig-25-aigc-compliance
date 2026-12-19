import datetime,io,pytest
from media import metadata,Image,encode

def test_signed():
    c2pa=pytest.importorskip('c2pa') if __import__('sys').version_info>=(3,10) else pytest.skip('use Python 3.12')
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes,serialization as ser
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID,ExtendedKeyUsageOID
    now=datetime.datetime.now(datetime.timezone.utc)
    ca,leaf=[ec.generate_private_key(ec.SECP256R1()) for _ in range(2)]
    name=lambda s:x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME,'Demo'),x509.NameAttribute(NameOID.COMMON_NAME,s)])
    def cert(k,root):
        b=(x509.CertificateBuilder().subject_name(name('CA' if root else 'Demo Signer')).issuer_name(name('CA'))
           .public_key(k.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(days=1))
           .not_valid_after(now+datetime.timedelta(days=1)).add_extension(x509.BasicConstraints(root,None),True)
           .add_extension(x509.KeyUsage(not root,False,False,False,False,root,root,False,False),True)
           .add_extension(x509.SubjectKeyIdentifier.from_public_key(k.public_key()),False)
           .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca.public_key()),False))
        if not root:b=b.add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.EMAIL_PROTECTION]),False)
        return b.sign(ca,hashes.SHA256()).public_bytes(ser.Encoding.PEM)
    info=c2pa.C2paSignerInfo(c2pa.C2paSigningAlg.ES256,cert(leaf,False)+cert(ca,True),
        leaf.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.NoEncryption()),None)
    buf=io.BytesIO()
    manifest={'claim_generator_info':[{'name':'Moyi'}],'assertions':[{'label':'c2pa.actions','data':{'actions':[{'action':'c2pa.created','digitalSourceType':'http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia'}]}}]}
    with c2pa.Builder(manifest) as builder,c2pa.Signer.from_info(info) as signer:
        builder.sign(signer,'image/jpeg',io.BytesIO(encode(Image.new('RGB',(128,128)),'JPEG')),buf)
    b=buf.getvalue()
    m=metadata(b)['C2PA']['manifest']
    assert m and m['verified'] and m['trainedAlgorithmicMedia'] and m['claim_generator'] and m['subject']=='Demo Signer',m
    damaged=b[:-5]+bytes([b[-5]^1])+b[-4:]
    assert not metadata(damaged)['C2PA']['manifest']['verified']
