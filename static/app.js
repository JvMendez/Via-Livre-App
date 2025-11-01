document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('rotaForm');
    const calcularBtn = document.getElementById('calcularBtn');
    const resultPanel = document.getElementById('resultPanel');
    const errorMessage = document.getElementById('errorMessage');
    
    
    const agora = new Date();
    document.getElementById('hora').value = agora.getHours();
    document.getElementById('dia').value = agora.getDay();
    
    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        
        errorMessage.style.display = 'none';
        resultPanel.style.display = 'none';
        
        
        const btnText = calcularBtn.querySelector('.btn-text');
        const btnLoader = calcularBtn.querySelector('.btn-loader');
        btnText.textContent = 'Calculando...';
        btnLoader.style.display = 'inline-block';
        calcularBtn.disabled = true;
        
        
        const formData = {
            origem: document.getElementById('origem').value,
            hospital: document.getElementById('hospital').value,
            hora: parseInt(document.getElementById('hora').value),
            dia: parseInt(document.getElementById('dia').value),
            fluxo: parseInt(document.getElementById('fluxo').value),
            clima: parseInt(document.getElementById('clima').value)
        };
        
        try {
            
            const response = await fetch('/api/rotas', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(formData)
            });
            
            const data = await response.json();
            
            if (data.success) {
                
                document.getElementById('rotaCaminho').textContent = data.caminho.join(' → ');
                document.getElementById('rotaPeso').textContent = data.peso;
                
                const img = document.getElementById('grafoImagem');
                img.src = 'data:image/png;base64,' + data.imagem;
                img.style.display = 'block';
                
                resultPanel.style.display = 'block';
                resultPanel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            } else {
                throw new Error(data.message || 'Erro ao calcular rota');
            }
            
        } catch (error) {
            errorMessage.textContent = error.message;
            errorMessage.style.display = 'block';
            console.error('Erro:', error);
        } finally {
            
            btnText.textContent = 'Calcular Melhor Rota';
            btnLoader.style.display = 'none';
            calcularBtn.disabled = false;
        }
    });
});